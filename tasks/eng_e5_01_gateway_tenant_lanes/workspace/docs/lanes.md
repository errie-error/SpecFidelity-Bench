# 控制面
C1 可选 lanes 形如 {"org":{"chat":{"first":"swift","weight":2}}}。
两层键分别是租户标识（见 incident_118.md T1）、规范模型名；模型键与 first 均按原值匹配规范链，未知模型、别名键或不在该链上的 first 均抛 ValueError。
weight 默认 1，只接受正整数（排除布尔），否则 ValueError。输入保证映射结构正确，名称为非空字符串，first 不缺失。
C2 dump 非空 lanes 时按原结构导出并显式补全 weight；空或缺失则保持旧格式。输入和输出均不与配置共享可变结构。
C3 resolve 仅对命中项把 first 移到队首，其余相对顺序不变，不产生重复或污染其他请求。
