# 嵌入式配置
O1 Settings 增加 sections: bool = False；构造及 load 严格要求内建 bool，否则 ValueError("sections")。width 校验优先，未知选项忽略。
O2 export 仍写 width，仅启用时另写 sections: true；v1 格式不变，老快照缺字段即关闭。

O3 在 sections 之后增加 `diverse: bool = False`（精选）。构造和 load 依次校验 width、sections、diverse；diverse 不是内建 bool，或为 True 但 sections 未启用，均抛 `ValueError("diverse")`。仅开启精选时 export 才追加 `diverse: true`，缺失即普通模式；旧的 `sections: true` 仍逐片返回。
