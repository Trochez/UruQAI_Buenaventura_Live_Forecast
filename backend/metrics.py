"""Descriptive metrics on one source, a common paired cohort. No scientific GO."""
from datetime import timedelta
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

def episode_metrics(timed_pairs):
    """Frozen core.runs: contiguous six-hour true masks; gaps split episodes."""
    rows=sorted(timed_pairs,key=lambda x:utc(x[0]))
    if len({t for t,*_ in rows})!=len(rows):
        raise ValueError("duplicate timestamp")
    def groups(mask):
        result=[]
        for i,row in enumerate(rows):
            if mask(row):
                if not result or i!=result[-1][-1]+1 or utc(row[0])-utc(rows[result[-1][-1]][0])!=timedelta(hours=6):
                    result.append([])
                result[-1].append(i)
        return result
    events=groups(lambda r:r[3])
    false=groups(lambda r:r[2] and not r[3])
    n=len(rows)
    hits=sum(any(rows[i][2] for i in g) for g in events)
    m=binary_metrics([tuple(r[1:]) for r in rows])
    rec=hits/len(events) if events else None
    duration=m["fp"]/n if n else None
    fg30=len(false)*120/n if n else None
    # Frozen weights; undefined operands explicitly yield N/D per prospective protocol.
    operands=(m["AP"],m["precision"],m["recall_issue"],rec,m["Brier"],duration,fg30)
    score=None if any(x is None for x in operands) else (
        .2*m["AP"]+.2*m["precision"]+.15*m["recall_issue"]+.2*rec+
        .1*(1-m["Brier"])+.1*(1-duration)+.05*max(0,1-fg30/10))
    return dict(n_episodes=len(events),episode_hits=hits,recall_episode=rec,
                false_groups=len(false),false_groups_30d=fg30,false_duration=duration,
                score=score,**m)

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
            pairs=[(t,*v[model]) for (t,k),v in paired.items() if k==h]
            m=episode_metrics(pairs)
            out.append(dict(horizon=h,model=model,source=source,cohort_id=cohort_id,as_of=as_of,warmup=warmup,n_eligible=len(eligible),coverage=len(pairs)/len(eligible) if eligible else None,status="DESCRIPTIVE" if m["n_episodes"]>=10 and eligible and len(pairs)/len(eligible)>=.95 else "DESCRIPTIVE_INSUFFICIENT",**m))
    return out
