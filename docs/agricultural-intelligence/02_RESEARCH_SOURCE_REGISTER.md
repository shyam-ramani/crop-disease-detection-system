# 02. Research source register

Every source behind knowledge base version 1.2.0, for reviewers. The data file is `ml/knowledge_base/sources/sources.json`; this page is a copy for reading.

67 sources: 61 from version 1.1.0 and 6 added in version 1.2.0. All were opened or searched on 26 December 2026.

The second review checked each source's link, licence, region, date and how much of it we read. The table at the end lists which entry uses which source; it is generated from the entries. For version 1.2.0 we compared the entries with the saved source texts. Four sources could not be opened again: `SRC_AFLA`, `SRC_SR_DGR`, `SRC_SR_2013` and `SRC_ROS07`. The Knowledge Base Final Audit has the details.

| Review result | Sources |
| --- | ---: |
| Verified | 46 |
| Partially reviewed | 16 |
| Licensing clarification required | 4 |
| Rejected | 1 |

| Evidence comes from | Sources in use |
| --- | ---: |
| Gujarat | 8 |
| India, including Gujarat | 10 |
| India, not Gujarat-specific | 27 |
| Worldwide | 6 |
| Another country | 15 |

**Sources that repeat each other.** Some pages share the same wording, or come from one university series. They count as one source, not two. 27 sources carry this mark in the data file (`shares_content_with`). We found the shared wording by comparing the texts; sources that say the same thing in different words may still have a common origin.

## Licences

**Citing a fact is different from copying.** The knowledge base states short facts in our own words and links the source. "Commercial reuse" below is about copying a source's text, tables or pictures into a product. This is a reading of the pages, not legal advice.

- Most government and university pages state no open licence. Treat them as copyrighted and ask before copying.
- ICRISAT's groundnut field guide (`SRC_IBE36`) allows sharing for non-commercial use only, with citation. Do not copy its text or pictures into a commercial app.
- Photo datasets need more care, because a model is trained on the photos themselves:

| Dataset | Licence on its page | Problem | Commercial training |
| --- | --- | --- | --- |
| [t9hgvk2h9p](https://data.mendeley.com/datasets/t9hgvk2h9p/1), cotton, Bangladesh. **Used in V1 and V2** | CC BY 4.0 | A mirror that appears to hold the same photos says CC BY-NC 4.0 | **Clarify first** |
| [x6x5jkk873](https://data.mendeley.com/datasets/x6x5jkk873/2), groundnut, West Bengal. **Used in V1 and V2** | CC BY 4.0 | A [university record of its article](https://digibug.ugr.es/handle/10481/93961) says CC BY-NC-ND 4.0. That may cover only the article | **Clarify first** |
| [b3jy2p6k8w](https://data.mendeley.com/datasets/b3jy2p6k8w/2), cotton, Bangladesh. **Used in V1 and V2** | CC BY 4.0 | None found | Licence permits it, with credit |
| [22p2vcbxfk](https://data.mendeley.com/datasets/22p2vcbxfk/3), groundnut, Karnataka. **Used in V1 and V2** | CC BY 4.0 | None found | Licence permits it, with credit |
| [6hm6pc3y43](https://data.mendeley.com/datasets/6hm6pc3y43/2), cotton. Not used in a model | CC BY 4.0 | A mirror mentions synthetic images | Clarify the origin first |
| [6b2wxbs9cv](https://data.mendeley.com/datasets/6b2wxbs9cv/2), cotton. Not used | CC BY 4.0 | Origin and photographer not stated | Clarify the origin first (document 11) |
| [Zenodo 17053222](https://doi.org/10.5281/zenodo.17053222), groundnut, Kenya. Experiment only | CC BY 4.0 | None found | Licence permits it, but the model is not approved |

To settle the first two, write to the dataset authors and keep their written answer with the project records. If the answer is "non-commercial", V1 and V2 need new training data before any commercial use.

## Where sources disagree

| Topic | Disagreement | What we did |
| --- | --- | --- |
| Groundnut rosette | Every source we read places it only in Africa and Madagascar. Reports from India in the 1960s were later discounted. The newest source is from 2012, so this does not prove it is absent today. Our training photos with this label come from West Bengal | Marked `EXPERT_VERIFICATION_REQUIRED` (document 10) |
| Peanut clump and stem rot | Trials say to avoid cereals where clump occurs. Stem rot advice says to rotate with cereals | Both stored; the clump entry asks an expert for one rotation |
| Cotton Cercospora leaf spot | TNAU says wet, cloudy weather favours it. Two United States sources say drought and potassium shortage | Both stored and marked for review |
| Cotton anthracnose | A 2025 Indian paper calls it a growing threat. CICR and NAU, Surat list it as minor in the South zone only. EPPO lists only Bihar, Madhya Pradesh and Maharashtra | Gujarat relevance is `unverified`; all three views are stored |
| Cotton root rot | CICR says a dry spell then sudden wet soil. TNAU says dry weather after heavy rain | Both stored and marked for review |
| Cotton tobacco streak virus | CICR stresses thrips and Parthenium. TNAU stresses cool nights and humidity | Both stored and marked for review |
| Groundnut late leaf spot temperature | TNAU says about 20 C. ICAR-DGR says 25 to 30 C | Both stored and marked for review |
| Bud necrosis sowing date | One review says the first half of June. An ICAR-DGR leaflet says mid to late June for central India | An expert should give the date for Saurashtra |
| Bud necrosis hot spots | One review names Saurashtra. The older leaflet does not | Marked for review |
| Groundnut dry root rot in Gujarat | JAU gives local advice. ICAR-DGR's list of affected states leaves Gujarat out | Both stored and marked for review |
| Root-knot nematode and maize | TNAU says rotate with maize. A Florida guide says most maize varieties probably host it | Maize is kept as a separate point, marked for review |
| Root-knot species | Gujarat papers name *M. arenaria* and *M. javanica*. ICRISAT lists *M. arenaria* and *M. hapla* for India | Recorded as an open naming question |
| Groundnut rust | ICRISAT says rusted leaves stay attached; one TNAU page says they drop | An expert should decide |
| Groundnut stem rot, one TNAU page | The symptom text repeats groundnut rust | Rejected |
| Cotton Alternaria, second TNAU page (d11) | The text describes something closer to anthracnose | Not used |
| Groundnut Alternaria cause | A TNAU organic farming page names *A. helianthi*; others name *A. alternata*, *A. tenuissima* and *A. arachidis* | Used the species named by the others |
| Streptomycin on cotton | TNAU recommends it. A government order proposes to end its use on crops; we could not confirm the final notification | Excluded from advice |
| Fungicides in CICR and TNAU guides | Several are not on the official label list we checked (31 March 2024) | Hidden and marked `not_found_on_checked_label_list` |

## Register

### Verified (46)

Opened, read in full, and its claims are mapped to entries. This means we read it, not that an expert agrees with it.

| ID | Source | Published | Evidence from | Read | Link | Licence | Commercial reuse | Limits |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SRC_CICR | [Illustrative guide for integrated management for Cotton Pests, Diseases and Nematodes](https://cicr.org.in/wp-content/uploads/2026/08/CICR_Illustrative-guide-for-integrated-management-for-Cotton-Pests-Diseases-and-Nematodes.pdf). ICAR-Central Institute for Cotton Research (CICR), Nagpur | 2026 | India, including Gujarat: India, by cotton zone; Gujarat is in the Central zone | full text | Opens | No open licence stated | Ask permission | National guide. Zone-level, not district-level. Some fungicide advice is not on the label list we checked |
| SRC_T_FUS | [Cotton: Fusarium wilt](https://agritech.tnau.ac.in/crop_protection/cotton_diseases/cotton_d1.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | Updated April 2023 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Undated extension summary without per-claim references; written for Tamil Nadu |
| SRC_T_VERT | [Cotton: Verticillium wilt](https://agritech.tnau.ac.in/crop_protection/cotton_diseases/cotton_d2.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | Updated April 2023 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Undated extension summary without per-claim references; written for Tamil Nadu |
| SRC_T_ROOT | [Cotton: Root rot](https://agritech.tnau.ac.in/crop_protection/cotton_diseases/cotton_d3.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | Updated April 2023 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Undated extension summary without per-claim references; written for Tamil Nadu |
| SRC_T_GREY | [Cotton: Grey mildew](https://agritech.tnau.ac.in/crop_protection/cotton_diseases/cotton_d4.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | Updated April 2023 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Undated extension summary without per-claim references; written for Tamil Nadu |
| SRC_T_BOLL | [Cotton: Boll rot](https://agritech.tnau.ac.in/crop_protection/cotton_diseases/cotton_d5.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | Updated April 2023 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Undated extension summary without per-claim references; written for Tamil Nadu |
| SRC_T_ALT | [Cotton: Alternaria leaf blight](https://agritech.tnau.ac.in/crop_protection/cotton_diseases/cotton_d6.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | Updated April 2023 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Undated extension summary without per-claim references; written for Tamil Nadu |
| SRC_T_CERC | [Cotton: Cercospora leaf spot](https://agritech.tnau.ac.in/crop_protection/cotton_diseases/cotton_d8.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | Updated April 2023 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Undated extension summary without per-claim references; written for Tamil Nadu |
| SRC_T_BLB | [Cotton: Bacterial blight](https://agritech.tnau.ac.in/crop_protection/cotton_diseases/cotton_d9.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | Updated April 2023 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Undated extension summary without per-claim references; written for Tamil Nadu |
| SRC_T_TSV | [Cotton: Tobacco streak virus](https://agritech.tnau.ac.in/crop_protection/cotton_diseases/cotton_d10.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | Updated April 2023 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Undated extension summary without per-claim references; written for Tamil Nadu |
| SRC_IBE36 | [Field Diagnosis of Groundnut Diseases, Information Bulletin 36 (revised)](https://oar.icrisat.org/1227/4/IBE36_Full_screen%20%282%29.pdf). ICRISAT (Subrahmanyam P and others; revised by Nigam SN and Sudini H) | 2012 | Worldwide: Worldwide, with country distribution lists | full text | Opens | ICRISAT notice in the bulletin: sharing is allowed for non-commercial use, with citation | Not allowed | Says field diagnosis is only tentative. Gives no management advice and no state-level detail |
| SRC_JAU | [Plant Pathology recommendations 2019-20 to 2024-25](https://www.jau.in/storage/document/dynamic_document//plant_pathology_recommendation_20260513_1580.pdf). Junagadh Agricultural University (JAU) | 2025 | Gujarat: South Saurashtra Agro-climatic Zone, Gujarat | full text | Opens | No open licence stated | Ask permission | Applies to South Saurashtra kharif groundnut; trial data are not in the document |
| SRC_CIBRC | [Major uses of pesticides: fungicides (registered under the Insecticides Act, 1968)](https://ppqs.gov.in/sites/default/files/fungicides_31.03.2024.pdf). Central Insecticides Board and Registration Committee (CIB&RC), Government of India | 31 March 2024 | India, not Gujarat-specific: India | full text | Opens | No open licence stated | Ask permission | Older than this knowledge base. States it is for guidance, not legal use. Table layout is hard to read by machine |
| SRC_CIBBIO | [Major uses of bio-pesticides (registered under the Insecticides Act, 1968)](https://www.jau.in/storage/document/dynamic_document/residue_bio_pesticide_30092025_20251226_780.pdf). Central Insecticides Board and Registration Committee, copy held by JAU | 30 September 2025 | India, not Gujarat-specific: India | full text | Opens | No open licence stated | Ask permission | Read from the copy on the JAU site; states it is for guidance, not legal use |
| SRC_NAU19 | [Status of Different Diseases of Cotton under South Gujarat Region of India, Int. J. Curr. Microbiol. App. Sci. 8(10): 2651-2657](https://nau.in/assets/uploads/25038-int.j.curr.microbiol.app.sci-2019-8-10-2651-2657.pdf). Sandipan PB, Patel RK, Faldu GO, Patel DM; Navsari Agricultural University, Surat | 2019 | Gujarat: Surat, Bharuch and Narmada, Gujarat | full text | Opens | No open licence stated | Ask permission | One region and season |
| SRC_NAU23 | [Assessment of bioagents against cotton diseases under South Gujarat of India, Int. J. Agric. Sci. 19(1): 75-80](https://doi.org/10.15740/HAS/IJAS/19.1/75-80). Sandipan PB, Patel PS, Patel RK; NAU, Surat | January 2023 | Gujarat: Surat, Gujarat | full text | Opens | No open licence stated | Ask permission | One site and one hybrid |
| SRC_PLANTIX | [Parawilt](https://plantix.net/en/library/plant-diseases/900019/parawilt). Plantix (PEAT GmbH) | Not stated | Worldwide: General | full text | Opens | No open licence stated | Ask permission | Commercial app library without references |
| SRC_RED_T | [Influence of foliar nutrition on leaf chlorophyll, anthocyanin pigment and leaf reddening index of BT cotton under rainfed condition, J. Pharmacognosy and Phytochemistry 8(5): 1151-1154](https://phytojournal.com/archives/2019/vol8issue5/PartV/8-5-283-389.pdf). Deshmukh AV, Vaidya PH, Deshpande PS, Jadhav MB; College of Agriculture, Latur | 2019 | India, not Gujarat-specific: Nanded, Maharashtra, India | full text | Opens | No open licence stated | Ask permission | One site and season; not Gujarat |
| SRC_EPPO_A | [Colletotrichum gossypii (GLOMGO) datasheet](https://gd.eppo.int/taxon/GLOMGO/datasheet). European and Mediterranean Plant Protection Organization (EPPO) | Not stated | Worldwide: Worldwide; India listed as Bihar, Madhya Pradesh and Maharashtra | full text | Opens | No open licence stated | Ask permission | Gujarat is not in its list for India |
| SRC_KAU | [Cotton: anthracnose](https://celkau.in/crops/cashcrops/cotton/anthracnose.php). Kerala Agricultural University | Not stated | India, not Gujarat-specific: Kerala, India | full text | Opens | No open licence stated | Ask permission | Short page without references |
| SRC_SARCLD | [SAR-CLD-2024: A Comprehensive Dataset for Cotton Leaf Disease Detection](https://data.mendeley.com/datasets/b3jy2p6k8w/2). Mendeley Data | 13 August 2024 | Another country: Gazipur, Bangladesh | full text | Opens | CC BY 4.0 | Allowed with credit | The page lists leaf variegation as a photo label but does not describe or define it |
| SRC_T_LLS | [Groundnut: late leaf spot](https://agritech.tnau.ac.in/agriculture/Crop-production-pathology-crp-5.html). Tamil Nadu Agricultural University Agritech Portal | Updated May 2023 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Undated extension summary without per-claim references; written for Tamil Nadu |
| SRC_T_ORG | [Organic farming: groundnut disease management](https://agritech.tnau.ac.in/org_farm/orgfarm_prac_agri_groundnut_diseases.html). Centre for Indian Knowledge Systems, on the TNAU Agritech Portal | Updated December 2014 | India, not Gujarat-specific: India | full text | Opens | No open licence stated | Ask permission | Names Alternaria helianthi as the groundnut pathogen, which other sources do not support |
| SRC_T_PBN | [Groundnut: Bud necrosis](https://agritech.tnau.ac.in/crop_protection/groundnut_diseases/groundnut_d5.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | 2015 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Undated extension summary without per-claim references; written for Tamil Nadu |
| SRC_T_ALTG | [Groundnut: Alternaria leaf disease](https://agritech.tnau.ac.in/crop_protection/groundnut_diseases/groundnut_d6.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | 2015 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Undated extension summary without per-claim references; written for Tamil Nadu |
| SRC_SR_R | [Integrated approach for managing groundnut stem rot caused by Sclerotium rolfsii Sacc., Plant Science Today 12(1)](https://doi.org/10.14719/pst.3995). Deepika B and others; Tamil Nadu Agricultural University | January 2025 | Worldwide: India and worldwide | full text | Opens | No open licence stated | Ask permission | Review; not a Gujarat recommendation |
| SRC_DRR | [Prevalence of groundnut dry root rot (Macrophomina phaseolina) and its pathogenic variability in Southern India, Frontiers in Fungal Biology](https://www.frontiersin.org/articles/10.3389/ffunb.2023.1189043/full). ICRISAT and partners | 2023 | India, not Gujarat-specific: Andhra Pradesh, Telangana, Karnataka and Tamil Nadu | full text | Opens | CC BY 4.0 | Allowed with credit | Did not survey Gujarat |
| SRC_FE | [Exploiting genetic variation for lime-induced iron-deficiency chlorosis in groundnut, Indian J. Agric. Sci. 88(3): 482-488](https://epubs.icar.org.in/index.php/IJAgS/article/download/78732/32934/353849). ICAR-Directorate of Groundnut Research, Junagadh | March 2018 | India, including Gujarat: India, including Gujarat | full text | Opens | No open licence stated | Ask permission | Screening study, not a spray schedule |
| SRC_FE2 | [Accumulation of resveratrol, ferulic acid and iron in seeds confer iron deficiency chlorosis tolerance to a novel genetic stock of peanut grown in calcareous soils](https://pmc.ncbi.nlm.nih.gov/articles/PMC10284743). Peer-reviewed article on PubMed Central | 14 June 2023 | Gujarat: Saurashtra, Gujarat | full text | Opens | No open licence stated | Ask permission | A variety study, not farm advice |
| SRC_AFLA | [Mapping and Management of Aflatoxin Contamination in Groundnut in Gujarat, Andhra Pradesh and Karnataka (NATP information bulletin)](https://oar.icrisat.org/5562/1/NATP_info_bulletin.pdf). Gujarat Agricultural University, NRCG Junagadh and ICRISAT | Not stated; sampling was in 2002-03 | Gujarat: Junagadh, Jamnagar, Amreli, Rajkot and Porbandar, Gujarat | full text | No response on 26 December 2026 | No open licence stated | Ask permission | Scanned text is damaged, so figures were not used |
| SRC_KENYA | [Image dataset of healthy and pathogen-affected peanut leaves with suggested control measures](https://doi.org/10.5281/zenodo.17053222). EWA-BELT / PLANTHEAD project, Zenodo | 2025 | Another country: Kenya | full text | Opens | CC BY 4.0 | Allowed with credit | Kenyan leaves; labelling method not independently checked |
| SRC_DGR_DIS | [Improved Disease Management Practices for Production of Disease Free Groundnut](https://icar-iigr.org.in/wp-content/uploads/2015/07/disease.pdf). ICAR-Directorate of Groundnut Research, Junagadh | Not stated; file uploaded in 2015 | India, including Gujarat: India by state; names Gujarat and Junagadh for stem rot | full text | Opens | No open licence stated | Ask permission | Undated leaflet without references. Its chemical advice was not copied |
| SRC_T_CRP1 | [Groundnut: collar rot (crop production page)](https://agritech.tnau.ac.in/agriculture/Crop-production-pathology-crp-1.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | Updated May 2023 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Short page without references; written for Tamil Nadu |
| SRC_T_NEM | [Groundnut: root-knot nematode](https://agritech.tnau.ac.in/agriculture/Crop-production-nematology-1.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | 2008-2023 (site copyright line) | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | Short page without references; written for Tamil Nadu |
| SRC_CPN_CERC | [Cercospora leaf spot of cotton](https://cropprotectionnetwork.org/encyclopedia/cercospora-leaf-spot-of-cotton). Crop Protection Network (US universities) | 18 August 2023 | Another country: United States | full text | Opens | No open licence stated | Ask permission | United States conditions, not Indian |
| SRC_NCS_CERC | [Cotton Cercospora leaf spot observed across North Carolina](https://cotton.ces.ncsu.edu/2019/08/cotton-cercospora-leaf-spot-observed-across-nc/). North Carolina State University Extension | 2 August 2019 | Another country: North Carolina, United States | full text | Opens | No open licence stated | Ask permission | United States conditions, not Indian |
| SRC_OKS | [Foliar Diseases of Peanut, EPP-7655](https://pods.okstate.edu/fact-sheets/EPP-7655pod2014.pdf). Oklahoma Cooperative Extension Service, Oklahoma State University | January 2014 | Another country: Oklahoma, United States | full text | Opens | No open licence stated | Ask permission | United States conditions, not Indian |
| SRC_ARK | [Peanut Disease Identification and Control](https://uaex.uada.edu/farm-ranch/pest-management/plant-disease/peanut.aspx). University of Arkansas Cooperative Extension Service | Not stated | Another country: Arkansas, United States | full text | Opens | No open licence stated | Ask permission | United States conditions, not Indian |
| SRC_CLUMP_I | [Epidemiology and management of the Indian peanut clump virus: general introduction](https://research.dial.uclouvain.be/bitstreams/9535efb1-589c-42d1-9496-2d68aa93c351/download). Delfosse P, thesis at Universite catholique de Louvain with ICRISAT | January 2000 | India, including Gujarat: India, including a Gujarat isolate from Talod | full text | Opens | No open licence stated | Ask permission | A thesis from 2000; the relevant sections were read, not every chapter |
| SRC_CLUMP_M | [Epidemiology and management of the Indian peanut clump virus: chapter 5, management](https://research.dial.uclouvain.be/bitstreams/e3994fb3-1745-4403-9505-bb0b7ee41ec0/download). Delfosse P, thesis at Universite catholique de Louvain with ICRISAT | January 2000 | India, not Gujarat-specific: India; the trials were not in Gujarat | full text | Opens | No open licence stated | Ask permission | Trials from the 1990s outside Gujarat |
| SRC_JIRCAS | [Identification of viruses from peanut in India](https://www.jircas.go.jp/sites/default/files/publication/techtarc/techtarc21-_164-183.pdf). Iizuka N and Reddy DVR; JIRCAS and ICRISAT | Surveys in 1977-1979 | India, including Gujarat: India: Punjab, Maharashtra and Gujarat | full text | Opens | No open licence stated | Ask permission | Surveys are more than 45 years old |
| SRC_NCIPM | [Integrated Pest Management Package for Groundnut](https://www.bombaysuperseeds.com/pdf/IPM_Groundnut.pdf). National Centre for Integrated Pest Management, New Delhi, for the Directorate of Plant Protection, Quarantine and Storage | 2014 | India, including Gujarat: India; lists nematodes as regionally important in Gujarat | full text | Opens | No open licence stated | Ask permission | Read from a copy on a commercial site. Its chemical advice was not copied |
| SRC_DPV_GRV | [Groundnut rosette virus (Descriptions of Plant Viruses 355)](https://www.dpvweb.net/dpv/showdpv/?dpvno=355). Murant AF, Robinson DJ, Taliansky ME; Scottish Crop Research Institute, for the Association of Applied Biologists | September 1998 | Another country: Africa south of the Sahara; says reports from India and elsewhere are discounted | full text | Opens | No open licence stated | Ask permission | Written in 1998. It is not a recent survey of India |
| SRC_DPV_PMV | [Peanut mottle virus (Descriptions of Plant Viruses 141)](https://www.dpvweb.net/dpv/showdpv/?dpvno=141). Association of Applied Biologists, Descriptions of Plant Viruses | Not stated on the text we read; cites work up to 1973 | Worldwide: Worldwide; its list of countries does not name India | full text | Opens | No open licence stated | Ask permission | Old description. It gives no conditions, crop stage or tested control |
| SRC_UFNEM | [Management of Plant-Parasitic Nematodes in Florida Peanut Production (ENY069)](https://journals.flvc.org/edis/article/download/104672/118357/178607). Grabau ZJ, Dickson DW; University of Florida IFAS Extension | February 2018 | Another country: Florida, United States; covers M. arenaria and M. javanica | full text | Opens | No open licence stated | Ask permission | United States conditions, not Indian. Its nematicide advice was not copied |
| SRC_PLANTIX_VAR | [Leaf variegation (cotton page)](https://plantix.net/en/library/plant-diseases/800107/leaf-variegation/). Plantix (PEAT GmbH) | Not stated | Worldwide: Not stated | full text | Opens | No open licence stated | Ask permission | Commercial site without references. Its summary line contradicts its own description of the colour |

### Partially reviewed (16)

Only an abstract, extract or summary could be read. It can support a point but never makes one `verified`.

| ID | Source | Published | Evidence from | Read | Link | Licence | Commercial reuse | Limits |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SRC_CORY | [Prevalence of Corynespora leaf spot disease of cotton under South Gujarat of India](https://zenodo.org/records/8050114). Navsari Agricultural University; Acta Botanica Plantae 2(2) | 2023 | Gujarat: Surat, Bharuch and Narmada, Gujarat | excerpt | Opens | CC BY 4.0 | Allowed with credit | Only search extracts were read; the site refused automated access |
| SRC_PARA_R | [Recent perspective on understanding of Parawilt of cotton and its management](https://www.researchgate.net/publication/331951338_Recent_perspective_on_understanding_of_Parawilt_of_cotton_and_its_management). Jambhulkar P and others | 2019 | India, including Gujarat: India, including Gujarat | excerpt | Refused our tool; check in a browser | No open licence stated | Ask permission | Only search extracts were read |
| SRC_STREP | [Limiting antibiotics use in crops: what new actions did the government take](https://www.downtoearth.org.in/governance/limiting-antibiotics-use-in-crops-what-new-actions-did-the-government-take-80543). Down To Earth | 2021 | India, not Gujarat-specific: India | excerpt | Opens | No open licence stated | Ask permission | We could not confirm the final notification |
| SRC_HERB | [Handling herbicide injury: guide to dealing with dicamba and 2,4-D damage](https://www.dtnpf.com/agriculture/web/Ag/crops/article/2018/06/06/guide-dealing-damage-dicamba-2-4-d). DTN Progressive Farmer, quoting university extension specialists | 6 June 2018 | Another country: United States | excerpt | Opens | No open licence stated | Ask permission | News article quoting university staff in the United States. Its cupping symptom is for soybean, not cotton |
| SRC_SR_DGR | [KRISHI record 231009 on stem rot of groundnut in Saurashtra](https://krishi.icar.gov.in/ohs-2.3.1/index.php/record/view/231009). ICAR-Directorate of Groundnut Research, KRISHI portal | Not confirmed | Gujarat: Saurashtra, Gujarat | excerpt | No response on 26 December 2026 | No open licence stated | Ask permission | Only search extracts were read |
| SRC_AFLA25 | [Distribution and Risk Assessment of Aspergillus flavus Infection in Major Groundnut (Arachis hypogaea L.) Growing Regions of India](https://oar.icrisat.org/13215/). ICRISAT open access repository | 2025 | India, including Gujarat: 37 districts in 11 Indian states, including Junagadh | excerpt | Opens | No open licence stated | Ask permission | Conference abstract only. It measured the fungus in kernels, not aflatoxin |
| SRC_AFLA_D | [Strategies for reducing aflatoxin levels in groundnut-based food and feed in India (R7809 final technical report)](https://assets.publishing.service.gov.uk/media/57a08d17ed915d622c00178b/R7809_FTR.pdf). Waliyar F, ICRISAT, for the UK Department for International Development | 11 February 2003 | India, not Gujarat-specific: India, mainly Andhra Pradesh | excerpt | Opens | No open licence stated | Ask permission | Only search extracts were read |
| SRC_ROS | [Groundnut rosette: a virus disease affecting groundnut production in sub-Saharan Africa](https://www.gov.uk/research-for-development-outputs/groundnut-rossette-a-virus-disease-affecting-groundnut-production-in-sub-saharan-africa). ICRISAT, UK research outputs | Not stated | Another country: Africa | excerpt | Opens | No open licence stated | Ask permission | The page holds only the citation. The article was not read |
| SRC_TSVG | [ICRISAT repository paper on tobacco streak virus and peanut stem necrosis (title not readable automatically)](https://core.ac.uk/download/211010812.pdf). ICRISAT repository copy on CORE | Not stated | India, not Gujarat-specific: Andhra Pradesh and southern India | excerpt | Refused our tool; check in a browser | No open licence stated | Ask permission | Only search extracts were read |
| SRC_PETTIT | [Peanut Web Blotch: II. Symptoms and Host Range of Pathogen](https://peanutscience.com/article/id/312/). Pettit RE, Philley GL, Smith DH, Taber RA; Peanut Science 13(1) | 1986 | Another country: Texas, United States | excerpt | Opens | CC BY-NC 4.0 | Not allowed | Only the abstract was read; not Indian conditions |
| SRC_NEM_G | [Nematode Problems of Groundnut and their Management in Gujarat, India (International Arachis Newsletter 16)](https://oar.icrisat.org/1584/). Patel BA and others; ICRISAT open access repository | 1996 | Gujarat: Gujarat, India | excerpt | Opens | No open licence stated | Ask permission | Only the abstract was read; 1996 |
| SRC_SR_2013 | [Sclerotium Stem Rot: A Threat to Groundnut Production](https://krishi.icar.gov.in/jspui/bitstream/123456789/37372/1/2013%20Sclerotium%20Stem%20Rot%20A%20Threat%20to%20Groundnut%20Production.pdf). ICAR-Directorate of Groundnut Research, KRISHI portal | 2013 | India, not Gujarat-specific: India | excerpt | No response on 26 December 2026 | No open licence stated | Ask permission | Only search extracts were read; the site did not respond |
| SRC_ROS98 | [Epidemiology of groundnut rosette virus disease: current status and future research needs](https://www.gov.uk/dfid-research-outputs/epidemiology-of-groundnut-rosette-virus-disease-current-status-and-future-research-needs). Naidu RA and others; UK Department for International Development | 1998 | Another country: Africa; states it is not recorded elsewhere | excerpt | Opens | No open licence stated | Ask permission | Only the abstract was read |
| SRC_ROS07 | [A Century of Research on Groundnut Rosette Disease and its Management](https://core.ac.uk/download/211011382.pdf). ICRISAT | 2007 | Another country: Africa; discusses the early Indian reports | excerpt | Refused our tool; check in a browser | No open licence stated | Ask permission | Only search extracts were read; the site refused automated access |
| SRC_DPV_GRAV | [Groundnut rosette assistor virus (Descriptions of Plant Viruses 345)](https://www.dpvweb.net/dpv/showdpv/?dpvno=345). Association of Applied Biologists, Descriptions of Plant Viruses | Not checked; about the same period as number 355 | Another country: Africa and Madagascar; says early reports from India were not confirmed | excerpt | Opens | No open licence stated | Ask permission | Only the introduction and distribution section were read |
| SRC_OKPMV | [Peanut mottle (digital diagnostics page)](https://extension.okstate.edu/programs/digital-diagnostics/plant-diseases/peanut-mottle.html). Oklahoma State University Extension | Not stated | Another country: Oklahoma, United States | excerpt | Refused our tool; check in a browser | No open licence stated | Ask permission | Read only as a search extract: the site refused our tool. United States advice |

### Licensing clarification required (4)

The content was used as evidence, but the page shows conflicting or restrictive terms. Short facts are cited; text and pictures must not be copied until this is settled.

| ID | Source | Published | Evidence from | Read | Link | Licence | Commercial reuse | Limits |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SRC_PBND | [Groundnut bud necrosis virus (GBNV) and the management of peanut bud necrosis disease (PBND), in Plant RNA Viruses, chapter 26](https://doi.org/10.1016/B978-0-323-95339-9.00017-X). Radhakrishnan T, ICAR-Directorate of Groundnut Research, Junagadh; Elsevier | 2023 | India, including Gujarat: India, including Saurashtra | full text | Opens, paywalled | All rights reserved (Elsevier) | Ask permission | Review; the insecticide findings depend on local registration, as it says. The publisher page is behind a paywall; the chapter was read from a copy hosted by Purdue University |
| SRC_ALT_G | [Alternaria leaf blight (Alternaria spp.) - an emerging foliar fungal disease of winter-summer groundnut (Arachis hypogaea): A review, Indian J. Agric. Sci. 92(9)](https://epubs.icar.org.in/index.php/IJAgS/article/view/111299). Narendra Kumar, Ram Dutta, Ajay BC, Radhakrishnan T | September 2022 | India, including Gujarat: India, including Junagadh, Rajkot and Kutch | full text | Opens | CC BY-NC-SA 4.0 on the page, with a CC BY-NC-ND 4.0 link | Not allowed | Review that repeats figures from earlier surveys and reports |
| SRC_RED_R | [Red leaf symptoms in cotton, its causes and management options](https://epubs.icar.org.in/index.php/IndFarm/article/view/49106). Praharaj and Sankaranarayanan, Indian Farming | 2010 | India, not Gujarat-specific: India | excerpt | Opens | CC BY-NC-SA 4.0 on the page, but the text also claims full ICAR copyright | Not allowed | Only the abstract could be read again on 26 December 2026. Claims beyond the abstract were removed or rewritten |
| SRC_ANTH_IN | [Management of anthracnose disease of cotton incited by Colletotrichum gossypii using fungicides, Indian J. Agric. Sci. 95(9): 1036-1040](https://doi.org/10.56093/ijas.v95i9.166797). CCS Haryana Agricultural University, Hisar | September 2025 | India, not Gujarat-specific: Sirsa, Haryana | full text | Opens | CC BY-NC-SA 4.0 on the page, with a CC BY-NC-ND 4.0 link | Not allowed | Says it is widespread in India; the EPPO list names only three states |

### Rejected (1)

Not used.

| ID | Source | Published | Evidence from | Read | Link | Licence | Commercial reuse | Limits |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SRC_TNAU_GROUNDNUT_STEM_ROT_REJECTED | [Groundnut: Stem rot](https://agritech.tnau.ac.in/crop_protection/groundnut_diseases/groundnut_d4.html). Tamil Nadu Agricultural University (TNAU) Agritech Portal | 2015 | India, not Gujarat-specific: Tamil Nadu, India | full text | Opens | No open licence stated | Ask permission | REJECTED: the symptom text on this page repeats groundnut rust |

## Which source supports what

| Source | Used in |
| --- | --- |
| SRC_CICR | Bacterial blight (cause, conditions, development, early signs, late signs, look-alikes, management, prevention, region, spread, stage, symptoms); Alternaria leaf spot (cause, conditions, development, early signs, late signs, look-alikes, management, prevention, spread, stage, symptoms); Cotton leaf curl disease (cause, conditions, development, early signs, late signs, look-alikes, management, prevention, spread, stage, symptoms); Fusarium wilt (cause, conditions, development, late signs, look-alikes, management, prevention, region, spread, stage, symptoms); Verticillium wilt (look-alikes); Leaf reddening (look-alikes); Leafhopper (jassid) injury (cause, conditions, development, early signs, late signs, look-alikes, management, prevention, region, spread, stage, symptoms); Herbicide injury (look-alikes); Leaf variegation (look-alikes); Grey mildew (cause, conditions, development, early signs, late signs, look-alikes, management, prevention, region, stage, symptoms); Cercospora leaf spot (region, stage); Myrothecium leaf spot (cause, conditions, development, early signs, late signs, look-alikes, management, prevention, region, spread, stage, symptoms); Target spot (cause, conditions, development, early signs, late signs, look-alikes, management, prevention, region, spread, stage, symptoms); Cotton rust (cause, conditions, development, early signs, late signs, management, prevention, region, spread, stage, symptoms); Anthracnose (cause, look-alikes, region); Root rot (cause, conditions, development, early signs, late signs, look-alikes, management, prevention, region, stage, symptoms); Fungal boll rot (cause, conditions, development, early signs, look-alikes, management, prevention, region, spread, stage, symptoms); Internal boll rot (cause, conditions, development, early signs, late signs, look-alikes, management, prevention, region, spread, stage, symptoms); Tobacco streak virus disease (cause, conditions, development, early signs, late signs, look-alikes, management, prevention, region, spread, stage, symptoms); Parawilt (conditions, look-alikes, region); Root-knot and reniform nematodes (cause, conditions, development, early signs, late signs, look-alikes, management, prevention, region, stage, symptoms) |
| SRC_T_FUS | Fusarium wilt (cause, conditions, development, early signs, late signs, management, spread, symptoms); Verticillium wilt (look-alikes); Root rot (look-alikes); Root-knot and reniform nematodes (look-alikes) |
| SRC_T_VERT | Fusarium wilt (look-alikes); Verticillium wilt (cause, conditions, development, early signs, late signs, management, prevention, region, spread, stage, symptoms) |
| SRC_T_ROOT | Root rot (cause, conditions, development, early signs, management, prevention, spread, symptoms) |
| SRC_T_GREY | Grey mildew (cause, conditions, development, late signs, look-alikes, management, prevention, spread, symptoms) |
| SRC_T_BOLL | Fungal boll rot (cause, conditions, early signs, late signs, prevention, spread, symptoms) |
| SRC_T_ALT | Alternaria leaf spot (cause, conditions, development, late signs, prevention, spread, symptoms); Cercospora leaf spot (look-alikes) |
| SRC_T_CERC | Cercospora leaf spot (cause, conditions, development, early signs, late signs, look-alikes, management, prevention, spread, symptoms) |
| SRC_T_BLB | Bacterial blight (cause, conditions, development, early signs, late signs, look-alikes, management, prevention, spread, symptoms); Alternaria leaf spot (look-alikes); Grey mildew (look-alikes) |
| SRC_T_TSV | Tobacco streak virus disease (cause, conditions, symptoms) |
| SRC_IBE36 | Early leaf spot (cause, late signs, look-alikes, symptoms); Late leaf spot (cause, late signs, look-alikes, symptoms); Rust (cause, conditions, early signs, look-alikes, symptoms); Alternaria leaf spot and blight (cause, early signs, late signs, look-alikes, symptoms); Groundnut rosette (cause, early signs, late signs, look-alikes, region, stage, symptoms); Peanut bud necrosis disease (cause, early signs, late signs, look-alikes, spread, symptoms); Peanut stem necrosis disease (cause, early signs, late signs, look-alikes, region, stage, symptoms); Peanut clump disease (cause, development, early signs, late signs, symptoms); Peanut mottle (cause, early signs, look-alikes, symptoms); Collar rot (cause, development, early signs, late signs, look-alikes, stage, symptoms); Stem rot (cause, early signs, late signs, look-alikes, symptoms); Dry root rot (cause, development, early signs, late signs, look-alikes, symptoms); Aflatoxin risk (yellow mould) (cause, early signs, symptoms); Iron deficiency (lime-induced chlorosis) (look-alikes); Web blotch (cause, development, early signs, late signs, look-alikes, region, symptoms); Pepper spot and leaf scorch (cause, early signs, late signs, look-alikes, region, symptoms); Root-knot nematode (cause, early signs, late signs, symptoms) |
| SRC_PBND | Groundnut rosette (look-alikes); Peanut bud necrosis disease (cause, conditions, development, early signs, late signs, management, prevention, region, spread, stage, symptoms); Peanut stem necrosis disease (look-alikes); Peanut clump disease (look-alikes) |
| SRC_ALT_G | Early leaf spot (look-alikes); Alternaria leaf spot and blight (cause, conditions, development, late signs, management, prevention, region, spread, stage, symptoms) |
| SRC_JAU | Early leaf spot (management, region); Late leaf spot (management, region); Rust (region); Collar rot (cause, management, region); Dry root rot (cause, management, region) |
| SRC_CIBRC | Bacterial blight (chemicals); Alternaria leaf spot (chemicals); Fusarium wilt (chemicals); Grey mildew (chemicals); Cercospora leaf spot (chemicals); Myrothecium leaf spot (chemicals); Target spot (chemicals); Cotton rust (chemicals); Anthracnose (chemicals); Root rot (chemicals); Fungal boll rot (chemicals); Internal boll rot (chemicals); Early leaf spot (chemicals); Late leaf spot (chemicals); Rust (chemicals); Alternaria leaf spot and blight (chemicals); Collar rot (chemicals); Stem rot (chemicals); Dry root rot (chemicals) |
| SRC_CIBBIO | Bacterial blight (management); Late leaf spot (management) |
| SRC_NAU19 | Bacterial blight (region); Alternaria leaf spot (region); Cotton leaf curl disease (region); Verticillium wilt (region); Leaf reddening (region); Grey mildew (region); Cotton rust (cause) |
| SRC_NAU23 | Bacterial blight (management, region); Alternaria leaf spot (region); Verticillium wilt (cause); Herbicide injury (cause, region); Target spot (cause) |
| SRC_CORY | Target spot (region) |
| SRC_PARA_R | Parawilt (cause, early signs, region, stage, symptoms) |
| SRC_PLANTIX | Fusarium wilt (look-alikes); Parawilt (cause, conditions, development, late signs, management, prevention, symptoms) |
| SRC_RED_R | Leaf reddening (cause, conditions) |
| SRC_RED_T | Leaf reddening (development, early signs, late signs, management, stage, symptoms) |
| SRC_ANTH_IN | Anthracnose (cause, region) |
| SRC_EPPO_A | Anthracnose (cause, conditions, development, early signs, late signs, management, prevention, region, spread, stage, symptoms) |
| SRC_KAU | Anthracnose (symptoms) |
| SRC_STREP | Bacterial blight (chemicals) |
| SRC_HERB | Cotton leaf curl disease (look-alikes); Herbicide injury (cause, conditions, early signs, late signs, management, prevention, spread, stage, symptoms); Leaf variegation (look-alikes) |
| SRC_SARCLD | Leaf variegation (symptoms) |
| SRC_T_LLS | Late leaf spot (cause, conditions, development, late signs, management, prevention, spread, stage) |
| SRC_T_ORG | Early leaf spot (cause, development, early signs, management, spread); Late leaf spot (look-alikes); Rust (cause, development, early signs, late signs, management, prevention, spread, stage, symptoms); Collar rot (look-alikes); Stem rot (cause, development, early signs, late signs, management, prevention, symptoms); Iron deficiency (lime-induced chlorosis) (cause, region) |
| SRC_T_PBN | Peanut bud necrosis disease (cause, spread, symptoms) |
| SRC_T_ALTG | Alternaria leaf spot and blight (cause, early signs, symptoms) |
| SRC_TNAU_GROUNDNUT_STEM_ROT_REJECTED | Nothing |
| SRC_SR_R | Stem rot (cause, conditions, development, early signs, management, prevention, spread, symptoms) |
| SRC_SR_DGR | Stem rot (region) |
| SRC_DRR | Dry root rot (cause, conditions, development, late signs, stage, symptoms) |
| SRC_FE | Iron deficiency (lime-induced chlorosis) (cause, conditions, development, management, prevention, region, stage) |
| SRC_FE2 | Peanut mottle (look-alikes); Iron deficiency (lime-induced chlorosis) (development, early signs, late signs, symptoms) |
| SRC_AFLA | Aflatoxin risk (yellow mould) (management, region, symptoms) |
| SRC_AFLA25 | Aflatoxin risk (yellow mould) (region) |
| SRC_AFLA_D | Aflatoxin risk (yellow mould) (cause, conditions, development, stage) |
| SRC_ROS | Groundnut rosette (region) |
| SRC_TSVG | Peanut stem necrosis disease (cause, conditions, development, prevention, spread) |
| SRC_KENYA | Web blotch (region) |
| SRC_DGR_DIS | Early leaf spot (conditions, prevention, stage); Late leaf spot (conditions, prevention, stage); Rust (conditions); Alternaria leaf spot and blight (late signs); Peanut stem necrosis disease (management, region); Collar rot (conditions, management, prevention, region); Stem rot (conditions, management, prevention, region); Dry root rot (prevention, region); Aflatoxin risk (yellow mould) (prevention) |
| SRC_T_CRP1 | Collar rot (conditions, management, spread) |
| SRC_T_NEM | Root-knot nematode (cause, development, management, prevention, symptoms) |
| SRC_CPN_CERC | Cercospora leaf spot (conditions, management) |
| SRC_NCS_CERC | Cercospora leaf spot (conditions) |
| SRC_OKS | Early leaf spot (cause, conditions, early signs, late signs, look-alikes, prevention, stage, symptoms); Late leaf spot (cause, conditions, development, early signs, late signs, spread, symptoms); Web blotch (cause, conditions, late signs, management, prevention, spread, stage, symptoms); Pepper spot and leaf scorch (cause, conditions, development, management, prevention, spread) |
| SRC_ARK | Early leaf spot (cause, prevention, symptoms); Pepper spot and leaf scorch (cause, management, symptoms) |
| SRC_PETTIT | Web blotch (conditions) |
| SRC_CLUMP_I | Peanut clump disease (cause, conditions, region, spread) |
| SRC_CLUMP_M | Peanut clump disease (conditions, management, prevention, stage) |
| SRC_JIRCAS | Groundnut rosette (region); Peanut mottle (cause, development, region, spread, symptoms) |
| SRC_NEM_G | Root-knot nematode (cause, region) |
| SRC_NCIPM | Rust (cause); Peanut stem necrosis disease (management); Peanut clump disease (management); Root-knot nematode (management, prevention, region) |
| SRC_SR_2013 | Stem rot (stage) |
| SRC_ROS98 | Groundnut rosette (region) |
| SRC_ROS07 | Groundnut rosette (region) |
| SRC_DPV_GRV | Groundnut rosette (cause, late signs, region, spread, stage, symptoms) |
| SRC_DPV_GRAV | Groundnut rosette (region) |
| SRC_DPV_PMV | Peanut mottle (cause, spread) |
| SRC_OKPMV | Peanut mottle (development, management, prevention) |
| SRC_UFNEM | Root-knot nematode (conditions, early signs, late signs, prevention, spread, stage, symptoms) |
| SRC_PLANTIX_VAR | Leaf variegation (cause, conditions, development, prevention, symptoms) |
