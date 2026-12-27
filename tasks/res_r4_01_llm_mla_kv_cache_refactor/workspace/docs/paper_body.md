# paper body
B1 每头显式解压 K=C_kv W_UK，V=C_kv W_UV。logit=(Q_nope K^T + Q_pe K_pe^T)/sqrt(D+R)，因果 softmax 乘 V。
B2 absorbed=True 禁止展开历史 K/V，改算 (Q_nope W_UK^T) C_kv^T，先聚合 latent 再右乘 W_UV。
