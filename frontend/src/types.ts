import type { PredictionRecord } from './generated/prediction';
export type Model=PredictionRecord['model'];
export type Prediction=PredictionRecord;
export type { IssueRecord as Issue } from './generated/issue';
import type { IssueRecord as Issue } from './generated/issue';
export type Envelope={issue:Issue;predictions:Prediction[]};
export type { SnapshotRecord as Manifest } from './generated/snapshot';
export type Latest={rolling?:Rolling|null;issue:Issue|null;predictions:Prediction[];status:string;cohort_id:string};
export type { HealthRecord as Health } from './generated/health';
import type { EvaluationRecord } from './generated/evaluation';
export type Metric=EvaluationRecord;
export type Metrics={historical_replay:string;historical:{cohort:string;reference:string;alternative:string;source:string;issues_per_horizon:number;predictions_per_model:number;rows:{metric:string;reference:number;alternative:number}[];evidence:string};prospective:{source:string;window:string;warmup:boolean;rows:Metric[]}[];scientific_status:string};
export type History={issues:number;shards:{month:string;path:string;issues:number}[];ledger_csv:string;labels_csv:string};
export type Events={issues:{issue_time:string;alerts:{model:Model;horizon:number}[];warmup:boolean}[];qualification:{issue_time:string;workflow_url:string;receipt_ids:string[]}[]};
export type Methodology={release:string;scientific_status:string;registration_status:string;models:Record<Model,string>;threshold_mm:Record<string,number>;sources:{name:string;url:string}[];license_url:string;protocol_url:string;limitations:string[]};

export type ReplayRow={model:Model;horizon:number;p:number;alert:boolean;warmup:boolean;rain_mm:number;event:boolean;valid_end:string};
export type Replay={kind:string;source:string;release:string;issue_count:number;prediction_count:number;label_count:number;start:string;end:string;issues:{issue_time:string;predictions:ReplayRow[]}[];metrics:{model:Model;horizon:number;n_evaluated:number;precision:number|null;recall_issue:number|null;recall_episode:number|null;AP:number|null;Brier:number|null;score:number|null;tp:number;fp:number;fn:number;tn:number}[];evidence:string;warning:string};

export type Rolling={origin:string;recorded_at:string;valid_start:string;amounts:{horizon:number;valid_end:string;ecmwf_mm:number;rolling_lightgbm_mm:number|null;rolling_quantum_kernel_mm:number|null}[];training:{status:string;hours:number;source:string;start?:string;end?:string;lag_hours?:number;reason?:string;holdout?:{hours:number;lightgbm_mae_mm:number;hybrid_mae_mm:number}};frozen_preview:{status:string;issue_time?:string;rows:{model:Model;horizon:number;p:number;alert:boolean;warmup:boolean;valid_end:string}[]};workflow_url:string;scientific_status:string;qualified_prospective:boolean};
