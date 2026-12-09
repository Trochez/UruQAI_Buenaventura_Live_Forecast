"""Descriptive metrics on one source, a common paired cohort. No scientific GO."""
from .contracts import finite_number, HORIZONS, MODELS, utc
from .labels import validate_label

def average_precision(scores, outcomes):
    positives=sum(outcomes)
    if not positives:
        return None
    groups={}
    for p,y in zip(scores,outcomes,strict=True):
        groups.setdefault(p,[]).append(y)
    tp=fp=0
    ap=0.0
    for p in sorted(groups,reverse=True):
        block=groups[p]
        n=sum(block)
        tp+=n
        fp+=len(block)-n
        ap+=(n/positives)*tp/(tp+fp)
    return ap

def binary_metrics(pairs):
    if not pairs:
        return dict(n_evaluated=0,n_positive=0,tp=0,fp=0,tn=0,fn=0,precision=None,recall_issue=None,AP=None,Brier=None)
    for p,a,y in pairs:
        finite_number(p,0,1)
        if type(a) is not bool or type(y) is not bool:
            raise ValueError("boolean outcomes and decisions required")
    tp=sum(a and y for _,a,y in pairs)
    fp=sum(a and not y for _,a,y in pairs)
    tn=sum(not a and not y for _,a,y in pairs)
    fn=sum(not a and y for _,a,y in pairs)
    return dict(n_evaluated=len(pairs),n_positive=tp+fn,tp=tp,fp=fp,tn=tn,fn=fn,precision=tp/(tp+fp) if tp+fp else None,recall_issue=tp/(tp+fn) if tp+fn else None,AP=average_precision([p for p,_,_ in pairs],[y for _,_,y in pairs]),Brier=sum((p-y)**2 for p,_,y in pairs)/len(pairs))

def evaluate_common(envelopes,labels,source,as_of,cohort_id,warmup):
    cutoff=utc(as_of)
    eligible=[]
    for e in envelopes:
        i=e["issue"]
        if i["cohort_id"]==cohort_id and i["warmup"] is warmup and utc(i["recorded_at"])<=cutoff:
            eligible.append(e)
    seen=set()
    paired={}
    for e in eligible:
        t=e["issue"]["issue_time"]
        if t in seen:
            raise ValueError("duplicate issue")
        seen.add(t)
        rows=e["predictions"]
        for h in HORIZONS:
            label=labels.get((t,h))
            if label is None:
                continue
            validate_label(label)
            if label["source"]!=source or label["quality_status"]!="valid" or utc(label["available_at"])>cutoff:
                raise ValueError("invalid label for cohort")
            paired[t,h]={r["model"]:(r["p"],r["alert"],label["y"]) for r in rows if r["horizon"]==h}
            if set(paired[t,h])!=set(MODELS):
                raise ValueError("incomplete paired issue")
    out=[]
    for h in HORIZONS:
        for model in MODELS:
            pairs=[v[model] for (t,k),v in paired.items() if k==h]
            m=binary_metrics(pairs)
            out.append(dict(horizon=h,model=model,source=source,cohort_id=cohort_id,as_of=as_of,warmup=warmup,n_eligible=len(eligible),coverage=len(pairs)/len(eligible) if eligible else None,status="DESCRIPTIVE_INSUFFICIENT",recall_episode=None,score=None,**m))
    return out
