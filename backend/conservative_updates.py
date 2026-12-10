"""Same original model families; update existing leaves/neuronal weights in place on a copy.
Freeze scalers, PCA, original calibration and alert policy. QSVC is retained unchanged.
No new architecture; no validation labels passed into update().
"""
import copy
import numpy as np

def update_bundle(f,champion,policy,t,B,X,targets,n_replay,strength,max_delta=.03):
    import torch
    candidate=copy.deepcopy(champion);audit=[]
    for h,(y,rain) in targets.items():
        kinds=set()
        for family in ("lightgbm","hybrid"):
            c=policy[str(h)][family]
            kinds.add(c["branch"])
            if c["base"]:kinds.add(c["base"])
            if c["mode"]=="same":kinds.add(c["confirm"])
        for k in sorted(kinds):
            original=champion[h,k];m=candidate[h,k];branch=m.branch
            x=B[h] if k in ("QSVC_GEFS","LightGBM_GEFS","LGBM_base") else X[h]
            before=original.predict(x)
            # Give new data a bounded 20% total weight; retain A experience replay.
            w=np.ones(len(y),dtype=float)
            w[:n_replay]=.8/n_replay;w[n_replay:]=.2/(len(y)-n_replay)
            w*=len(y)
            if k.startswith("LGBM_") or k=="LightGBM_GEFS":
                old=original.branch.model.booster_
                # Leaf values only: preserve tree structures and original calibration.
                new=old.refit(x,y,decay_rate=strength["leaf_decay"],weight=w,num_threads=1)
                if new.num_trees()!=old.num_trees():raise ValueError("tree count changed")
                branch.model._Booster=new
                changed=old.model_to_string()!=new.model_to_string()
            elif k.startswith("QBM_") or k=="quantum_episode_net":
                # Preprocessing and classifier calibration are untouched.
                u=branch.sc.transform(x)
                if branch.selected is not None:u=u[:,branch.selected]
                if branch.pc is not None:u=branch.pc.transform(u)
                u=np.clip(branch.ss.transform(u),-4,4)
                U=torch.tensor(u,dtype=torch.float32);Y=torch.tensor(y,dtype=torch.float32);W=torch.tensor(w,dtype=torch.float32)
                net=branch.model;net.eval()
                initial=[p.detach().clone() for p in net.parameters()]
                with torch.no_grad():teacher=net(U).reshape(-1).detach().clone()
                optimizer=torch.optim.Adam(net.parameters(),lr=strength["learning_rate"])
                for _ in range(strength["steps"]):
                    optimizer.zero_grad();z=net(U).reshape(-1)
                    supervised=(W*torch.nn.functional.binary_cross_entropy_with_logits(z,Y,reduction="none")).mean()
                    # Preserve previous logits and constrain departure from prior parameters.
                    replay=torch.mean((z[:n_replay]-teacher[:n_replay])**2)
                    anchor=sum((p-q).square().mean() for p,q in zip(net.parameters(),initial,strict=True))
                    loss=supervised+2*replay+10*anchor
                    if not torch.isfinite(loss):raise ValueError("nonfinite training objective")
                    loss.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.0);optimizer.step()
                net.eval()
                changed=any(not torch.equal(p,q) for p,q in zip(net.parameters(),initial,strict=True))
            elif k=="QSVC_GEFS":
                changed=False # support-vector refit is not a local weight update
            else:raise ValueError("unsupported original branch: "+k)
            after=m.predict(x)
            delta=float(np.max(np.abs(after-before)))
            if not np.isfinite(after).all() or np.any((after<0)|(after>1)):raise ValueError("invalid candidate probability")
            audit.append({"horizon":h,"branch":k,"changed":bool(changed),"max_probability_delta":delta,"within_bound":delta<=max_delta})
    return candidate,audit
