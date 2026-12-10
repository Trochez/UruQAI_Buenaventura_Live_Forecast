"""Bounded Brier-directed update of original LightGBM/QBM branches.
No added trees, no new model families, no calibration/threshold changes.
Training-only acceptance uses original inference policy, A replay and new train rows.
"""
import copy
from .contracts import iso
from .metrics import episode_metrics

METHOD="BRIER_CONSTRAINED_V1"
STRENGTHS=(0.001,0.005,0.02)
UP=("precision","recall_issue","recall_episode","AP","score","tp")
DOWN=("Brier","fp")

def metrics(pred,t,ys,h,m):
    rows=pred[(pred.model==m)&(pred.horizon==h)].set_index("issue_time")
    return episode_metrics([(iso(v.to_pydatetime()),float(rows.loc[v,"p"]),bool(rows.loc[v,"alert"]),bool(y)) for v,y in zip(t,ys,strict=True)])

def nondegrade(a,b):
    return all(a[k] is not None and b[k] is not None and b[k]>=a[k]-1e-12 for k in UP) and all(a[k] is not None and b[k] is not None and b[k]<=a[k]+1e-12 for k in DOWN)

def brier_direction(p,y,slope,w):
    # Gradient of Brier loss with respect to the raw branch score,
    # through the archived logistic calibrator (one-dimensional).
    return 2*w*(p-y)*p*(1-p)*slope

def update(champion,policy,B,X,targets,n_a,strength):
    import numpy as np
    import torch
    candidate=copy.deepcopy(champion);audit=[]
    for h,y in targets.items():
        w=np.ones(len(y),dtype=float);w[:n_a]=.8/n_a;w[n_a:]=.2/(len(y)-n_a)
        kinds=set()
        for family in ("lightgbm","hybrid"):
            c=policy[str(h)][family];kinds.add(c["branch"])
            if c["base"]:kinds.add(c["base"])
            if c["mode"]=="same":kinds.add(c["confirm"])
        for k in sorted(kinds):
            old=champion[h,k];m=candidate[h,k];branch=m.branch
            x=B[h] if k in ("QSVC_GEFS","LightGBM_GEFS","LGBM_base") else X[h]
            p=old.predict(x);changed=False
            if k=="QSVC_GEFS":
                audit.append({"horizon":h,"branch":k,"changed":False,"max_probability_delta":0.,"within_bound":True});continue
            if m.scale is not None or m.cal.coef_.shape!=(1,1):raise ValueError("unsupported original calibration")
            slope=float(m.cal.coef_[0,0]);bias=float(m.cal.intercept_[0])
            if k.startswith("LGBM_") or k=="LightGBM_GEFS":
                booster=branch.model.booster_
                leaves=booster.predict(x,pred_leaf=True,num_threads=1)
                if leaves.ndim!=2 or leaves.shape[1]!=booster.num_trees():raise ValueError("leaf mapping")
                g=brier_direction(p,y,slope,w)
                # Positive curvature approximation, with damping and anchor to old leaves.
                curv=2*w*(p*(1-p)*slope)**2
                for j in range(leaves.shape[1]):
                    for leaf in np.unique(leaves[:,j]):
                        ix=leaves[:,j]==leaf
                        change=float(np.clip(-strength*g[ix].sum()/(curv[ix].sum()+.001)/leaves.shape[1],-.01,.01))
                        if change:
                            prev=booster.get_leaf_output(j,int(leaf));booster.set_leaf_output(j,int(leaf),prev+change);changed=True
                if booster.num_trees()!=old.branch.model.booster_.num_trees():raise ValueError("tree count")
            elif k.startswith("QBM_") or k=="quantum_episode_net":
                u=branch.sc.transform(x)
                if branch.selected is not None:u=u[:,branch.selected]
                if branch.pc is not None:u=branch.pc.transform(u)
                u=np.clip(branch.ss.transform(u),-4,4)
                U=torch.tensor(u,dtype=torch.float32);Y=torch.tensor(y,dtype=torch.float32);W=torch.tensor(w,dtype=torch.float32)
                teacher=torch.tensor(p,dtype=torch.float32);net=branch.model;net.eval()
                initial=[q.detach().clone() for q in net.parameters()]
                opt=torch.optim.Adam(net.parameters(),lr=strength*.05)
                for _ in range(4):
                    opt.zero_grad();pr=torch.sigmoid(net(U).reshape(-1)*slope+bias)
                    loss=(W*(pr-Y).square()).sum()+2*(pr[:n_a]-teacher[:n_a]).square().mean()+10*sum((q-a).square().mean() for q,a in zip(net.parameters(),initial,strict=True))
                    if not torch.isfinite(loss):raise ValueError("nonfinite Brier objective")
                    loss.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step()
                changed=any(not torch.equal(q,a) for q,a in zip(net.parameters(),initial,strict=True));net.eval()
            else:raise ValueError("unsupported branch "+k)
            q=m.predict(x)
            if not np.isfinite(q).all() or np.any((q<0)|(q>1)):raise ValueError("invalid probabilities")
            delta=float(np.max(abs(p-q)))
            audit.append({"horizon":h,"branch":k,"changed":bool(changed),"max_probability_delta":delta,"within_bound":delta<=.03})
    return candidate,audit

def select(engine,champion,policy,ta,ba,xa,ya,tt,bt,xt,yt):
    """Choose at most one candidate using only data passed as training.
    Retention A is in-sample; train chronology is a diagnostic, never independent.
    Exact frozen policy applied; keep all original A true-alert timestamps.
    """
    import numpy as np
    n=len(ta);targets={h:np.concatenate([ya[h],yt[h]]) for h in ya}
    B={h:np.vstack([ba[h],bt[h]]) for h in ya};X={h:np.vstack([xa[h],xt[h]]) for h in ya}
    oa=engine.predict(champion,policy,ta,ba,xa);ot=engine.predict(champion,policy,tt,bt,xt)
    trials=[]
    for strength in STRENGTHS:
        cand,audit=update(champion,policy,B,X,targets,n,strength)
        na=engine.predict(cand,policy,ta,ba,xa);nt=engine.predict(cand,policy,tt,bt,xt)
        rows=[]
        for h in ya:
            for m in ("lightgbm","hybrid"):
                a=metrics(oa,ta,ya[h],h,m);b=metrics(na,ta,ya[h],h,m)
                c=metrics(ot,tt,yt[h],h,m);d=metrics(nt,tt,yt[h],h,m)
                old=oa[(oa.horizon==h)&(oa.model==m)].set_index("issue_time").loc[ta]
                new=na[(na.horizon==h)&(na.model==m)].set_index("issue_time").loc[ta]
                preserve=bool(np.all(new.alert.to_numpy()[old.alert.to_numpy()&ya[h].astype(bool)]))
                train_ok=d["Brier"]<=c["Brier"]+1e-12 and d["tp"]>=c["tp"] and d["fp"]<=c["fp"]
                rows.append({"model":m,"horizon":h,"retention_baseline":a,"retention_candidate":b,"training_baseline":c,"training_candidate":d,"preserved_original_true_alerts":preserve,"pass":bool(nondegrade(a,b) and preserve and train_ok)})
        changed_lgbm=any(x["changed"] and x["branch"].startswith("LGBM") for x in audit)
        changed_qbm=any(x["changed"] and (x["branch"].startswith("QBM") or x["branch"]=="quantum_episode_net") for x in audit)
        improved=any(x["training_candidate"]["Brier"]<x["training_baseline"]["Brier"]-1e-12 for x in rows)
        passed=all(x["pass"] for x in rows) and all(x["within_bound"] for x in audit) and changed_lgbm and changed_qbm and improved
        trials.append({"strength":strength,"rows":rows,"audit":audit,"pass":bool(passed)})
        if passed:return cand,trials
    return None,trials
