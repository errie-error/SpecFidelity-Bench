# cache contract
K1 cache.KVCache.truncate(length) 将各层回退至绝对长度 length，更新 seen，裁掉末尾 KV，不可恢复已淘汰前缀。微基准容量至少为提示长度加 limit，两份缓存均以第 0 层 K=V=[1,T,1] 存放 token ID。
K2 两侧均先写入提示及整块草稿。拒绝时两侧调用 truncate 回到已接受前缀，再同时写入替代项。接受 EOS 时截去后缀。奖励项也写两侧。每轮结束与输出严格一致。
