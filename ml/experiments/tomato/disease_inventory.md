# Tomato Disease Inventory (Initial Research Inventory)

**Important:** This inventory documents botanical coverage and data availability honestly. **Do not claim complete coverage of all tomato diseases.**

| Category | Disease (Scientific / Common) | Key Leaf Symptoms | Similar-Looking Diseases | Leaf-Photo Distinguishable? | Available Local Data (Verified CC BY 4.0) | Supervised Training Status |
|---|---|---|---|---|---|---|
| **Healthy** | Healthy Tomato (*Solanum lycopersicum*) | Uniform green, smooth, no lesions/curling | Very early infections, mild nutrient deficiency | Yes | PlantDoc (`62`) + binary in `rnbsw72zb5.1` | **SUPPORTED (PlantDoc 8-class)** |
| **Fungal** | Early Blight (*Alternaria solani*) | Dark concentric "bull's-eye" rings, yellowing halo | Target Spot, Septoria, Late Blight | Moderate | PlantDoc (`84`) + Khan `Alternaria` (`20`, ambiguous species) | **SUPPORTED (PlantDoc 8-class)** |
| **Fungal** | Late Blight (*Phytophthora infestans*) | Water-soaked dark green/brown patches, white fuzzy margin | Early Blight, Gray Mold, Bacterial Blight | Moderate | PlantDoc (`110`) | **SUPPORTED (PlantDoc 8-class)** |
| **Fungal** | Septoria Leaf Spot (*Septoria lycopersici*) | Small circular spots with gray centers & dark margins | Bacterial Spot, Bacterial Speck, Early Blight | Moderate | PlantDoc (`149`) | **SUPPORTED (PlantDoc 8-class)** |
| **Fungal** | Leaf Mold (*Passalora fulva*) | Pale yellow upper spots; olive-velvety growth underneath | Powdery Mildew, Gray Mold, Early Blight | Moderate (underside best) | PlantDoc (`85`) | **SUPPORTED (PlantDoc 8-class)** |
| **Fungal** | Target Spot (*Corynespora cassiicola*) | Small brown concentric lesions | Early Blight, Septoria | Low–Moderate | PlantVillage only (`NOT local`); `swtt5wy2pr.1` is **fruit** | **UNSUPPORTED locally** |
| **Fungal** | Powdery Mildew (*Oidium* / *Leveillula*) | White powdery coating on leaf surface | Leaf Mold, residue/dust | High (when developed) | TLID (`NOT local`) | **UNSUPPORTED locally** |
| **Fungal** | Gray Mold (*Botrytis cinerea*) | Fuzzy grayish-brown necrotic lesions | Late Blight, Leaf Mold | Moderate | `c2x8rynybg.1` (`NOT local`) | **UNSUPPORTED locally** |
| **Fungal** | Anthracnose (*Colletotrichum* spp.) | Primarily sunken dark fruit lesions; minor leaf spotting | Early Blight (leaf) | **Low (fruit disease)** | None verified locally | **UNSUPPORTED** |
| **Fungal** | Fusarium Wilt (*Fusarium oxysporum* f. sp. *lycopersici*) | One-sided yellowing/wilting; vascular browning in stem | Bacterial Wilt, drought stress | **Low (needs stem cut)** | None verified locally | **UNSUPPORTED** |
| **Fungal** | Damping Off (*Pythium*, *Rhizoctonia*) | Seedling stem collapse at soil line | Transplant shock | **Low (seedling/stem)** | None verified locally | **UNSUPPORTED** |
| **Bacterial** | Bacterial Spot (*Xanthomonas* spp.) | Small dark greasy/water-soaked spots with yellow halo | Bacterial Speck, Septoria | Moderate (hard vs Speck) | PlantDoc (`105`) | **SUPPORTED (PlantDoc 8-class)** |
| **Bacterial** | Bacterial Speck (*Pseudomonas syringae* pv. *tomato*) | Tiny dark pinpoint specks with yellow halo | Bacterial Spot | **Low (microscopic/fruit)** | None verified locally | **UNSUPPORTED** |
| **Bacterial** | Bacterial Wilt (*Ralstonia solanacearum*) | Rapid whole-plant green wilt; bacterial ooze in stem | Fusarium Wilt, severe drought | **Low (needs stem test)** | `c2x8rynybg.1` (`NOT local`) | **UNSUPPORTED locally** |
| **Bacterial** | Bacterial Canker (*Clavibacter michiganensis*) | Marginal firing, stem cankers, bird's-eye fruit spots | Drought, Fusarium Wilt | **Low–Moderate** | None verified locally | **UNSUPPORTED** |
| **Viral** | Tomato Yellow Leaf Curl Virus (**TYLCV**) | Upward leaf curling, yellowing margins, stunting | Whitefly feeding, herbicide damage | Moderate–High | PlantDoc (`75`) | **SUPPORTED (PlantDoc 8-class)** |
| **Viral** | Tomato Mosaic Virus (**ToMV**) | Mottled light/dark green mosaic, distortion | TMV, nutrient deficiency, herbicide | Moderate | PlantDoc (`54`) | **SUPPORTED (PlantDoc 8-class)** |
| **Viral** | Tomato Spotted Wilt Virus (**TSWV**) | Bronzing, necrotic ringspots | Early Blight, physiological stress | Low–Moderate | None verified locally | **UNSUPPORTED** |
| **Pest** | Spider Mites (*Tetranychus urticae*) | Fine stippling, bronzing, webbing | Early nutrient/heat stress | Low–Moderate | PlantDoc (`2` only — **insufficient**) | **UNSUPPORTED (excluded)** |
| **Pest** | Leaf Miner (*Liriomyza* spp.) | Winding white serpentine trails inside leaf | Physical damage | High | Khan (`65`, plain-paper bg) + TLID (`NOT local`) | **RESEARCH-ONLY (external source)** |
| **Pest** | Whitefly-related damage (*Bemisia tabaci*) | Sooty mold, honeydew, yellowing, vector of TYLCV | TYLCV, Aphids | Low–Moderate | TLID (`NOT local`) | **UNSUPPORTED locally** |
