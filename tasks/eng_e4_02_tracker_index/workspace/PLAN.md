# 双读双写迁移
P1. 保持 Index 全部公开方法。loads 自动识别 docs/legacy.md 和 docs/layout.md；dumps 默认版本改为 2，
显式 version=1 仍回写旧数组。dumps 参数与 loads 解码后的对象版本字段均要求 type(version) is int，
不接受浮点数或布尔值（包括 2.0、True）。dumps 只支持 1、2；loads 的对象只支持 2，旧数组无需版本。
不支持的版本、错误类型或缺失对象版本字段均抛 ValueError("version")。
P2. 在内存维护增量索引，lookup 不得扫描历史；每次追加后查询和两种导出立即一致。
兼容性包括 Tracker.prune 的删除行为和原有深复制隔离。仅处理所述有效记录和明确列出的错误。

P3. 增量索引不限定私有数据结构。验收会固定有效键和返回行大小，增加同一步的覆盖历史，
比较命中与未命中时 lookup 的工作量（src.index 内 Python 指令数及 run 相等比较次数），
不按墙钟耗时判定。run 可为保持原字符串相等、散列与排序语义的 str 子类，允许转为普通 str。

P4. 在 Index 增加 changes(cursor) 和 merge(base_text, incoming_text)。先按 docs/legacy.md
识别写入与删除，再按 docs/layout.md 的全局位置提取增量，按 docs/merge.md 回并。
这两项允许读取流水；不能改变 v1/v2 格式或依赖只存在于内存中的同步标记。
合并只操作索引，不同步文件实体；成功后立即适用 P2，失败后所有读写行为应与调用前一致。

P5. merge 支持可选关键字 `fields=False`（只传布尔值）。默认沿用 P4；True 时仅将
docs/merge.md M2 最后一种冲突交给 docs/fields.md，按 docs/layout.md V4 留存审计记录。
M1 的先后顺序、墓碑优先、整批原子性和跨版本重试约定不变。
