# v4 上线冻结
P1. 冲突按 PLAN v4 > docs/adr.md v3 > docs/review.md v2 > docs/rfc.md v1；仅覆盖冲突字段，未提及的沿用。
P2. 最新保障占用一个普通名额，limit 为零时取消该保障。先选最新再用余量排名，不重复占位。
P3. 最终返回按原输入顺序排列的保留 ID 列表，不按排名。Checkpoints.prune 仍按登记顺序返回删除 ID，
dry_run 不能改变状态，pin 的修改立即生效。

P4. docs/scoring.md 是 v4 随附的离线评分接入记录，补全 D2 的分档输入；
序位仍按 C2，名额仍按 P2。不要用评分状态判断最新保障资格。
