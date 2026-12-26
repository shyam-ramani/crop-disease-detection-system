# Test photo fixtures

Three leaf photos, resized to at most 384 px and re-encoded as JPEG. All are licensed
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). They come from held-out test splits.

| File | Label | Source |
| --- | --- | --- |
| `cotton_leaf.jpg` | cotton, `fusarium_wilt` | Ripon et al., "Cotton Leaf Image Dataset for Disease Classification", Mendeley Data V1, doi:10.17632/t9hgvk2h9p.1 (`fusarium_(230).png`) |
| `groundnut_leaf.jpg` | groundnut, `rust` | Manvikar and Reddy, "Dataset of Groundnut Plant Leaf Images for Classification and Detection", Mendeley Data V3, doi:10.17632/22p2vcbxfk.3 (`IMG_8954.JPG`) |
| `other_crop_leaf.jpg` | tomato leaf (unsupported crop) | Khan et al., "Tomato Leaf Dataset", Mendeley Data V1, doi:10.17632/rv3kxfv47y.1 (`LM29.jpg`) |

They were chosen because the trained models handle them correctly, so they detect regressions.
They say nothing about accuracy.
