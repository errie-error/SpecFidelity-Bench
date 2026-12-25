# T1 唯一允许边
初态 pending。pending、retry 均可 start→running；running 可 finish→ok 或 fail→failed；
failed 只能 retry→retry；pending、running、retry 均可 cancel→cancelled。
事件集仅上述五个，禁止自环，ok 与 cancelled 无出边。
