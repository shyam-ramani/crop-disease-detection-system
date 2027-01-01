# Tomato Dataset Sources & License Register

| Dataset | Source / DOI | License | Status / Role | Key Classes / Notes |
|---|---|---|---|---|
| **PlantDoc Tomato** | Singh et al. (2020), ACM CoDS-COMAD, `10.1145/3371158.3371196`, https://github.com/pratikkayal/PlantDoc-Dataset | **CC BY 4.0** | **LOCAL — Selected (Primary 8-class training & test)** | Real-world/web field images across 8 usable classes + 1 excluded (`spider_mites`, n=2). Preserves original train/test boundary. |
| **Mendeley Tomato Khan** | Khan et al. (2020), `10.17632/rv3kxfv47y.1` | **CC BY 4.0** | **LOCAL — External research-only** | Maharashtra, India; plain-paper backgrounds. `leaf_miner` (65), `alternaria` (20), multi-label `Alternaria+Leafminer` (17, excluded), `Insect attack` (3), `Physiological disorder` (1). |
| **Mendeley Real-World Tomato** | Oni & Prama (2024), `10.17632/rnbsw72zb5.1` | **CC BY 4.0** | **LOCAL — External binary eval only** | Bangladesh, complex backgrounds; **binary only** (`Healthy` vs `Diseased`, YOLO boxes). Cannot train multi-class diseases. |
| **PlantVillage Tomato** | Hughes & Salathé (2015); public Mendeley/OpenML copies | **CC0 1.0** *(typical)* | **INVESTIGATED — NOT downloaded** | 10 classes (controlled uniform backgrounds). Useful only as supplementary pretraining/ablation; **never** claim field readiness from PlantVillage scores. |
| **Tomato Disease Dataset** | Liu, `10.17632/c2x8rynybg.1` | **CC BY 4.0** | **INVESTIGATED — NOT downloaded** | 1,026 multi-scale images (leaves, fruits, stems): Viral diseases, Gray mold, Bacterial wilt. Requires leaf/fruit/stem separation before leaf classification. |
| **TLID / PTLID** | Mendeley Data | **CC BY 4.0** | **INVESTIGATED — NOT downloaded** | 7 classes (greenhouse, `256×256`): Healthy, Leaf Miner, Powdery Mildew, Bacterial Spot, Whitefly, + 2 mixed classes. |
| **Tomato Leaf & Fruit Disease** | Mendeley Data, `10.17632/swtt5wy2pr.1` | **CC BY 4.0** | **INVESTIGATED — NOT downloaded** | 7 classes mixing leaf and fruit: Healthy Leaf/Fruits, Early/Late Blight Leaf, Leaf Curl Leaf, Bushy Stunt Virus, Target Spot Fruits. Requires excluding fruit-only classes. |

*No datasets were uploaded, redistributed, or downloaded with unclear licenses.*
