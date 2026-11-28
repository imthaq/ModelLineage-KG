# Link prediction on held-out derivedFrom links

Split (seed 42): 236 train / 31 validation / 47 test links. TransE dim=50, margin=1.0, lr=0.05, epochs=300. Soft-rule weights tuned on validation: Weights(emb=1.0, size=1.0, name=2.0, author=0).

| method | n | MRR | Hits@1 | Hits@3 | Hits@10 | mean rank | median rank |
|---|---|---|---|---|---|---|---|
| popularity | 47 | 0.212 | 0.085 | 0.319 | 0.468 | 40.0 | 15.0 |
| embedding | 47 | 0.302 | 0.149 | 0.362 | 0.617 | 20.4 | 7.0 |
| rules | 47 | 0.555 | 0.426 | 0.638 | 0.766 | 10.4 | 2.0 |
| hybrid | 47 | 0.602 | 0.447 | 0.745 | 0.809 | 7.4 | 2.0 |

Hard rules wrongly pruned 0 of 47 true test links:

- none

All numbers are PREDICTION quality, measured against links that exist in the KG but were hidden from training. Predicted links are never added to the stored or inferred graphs.
