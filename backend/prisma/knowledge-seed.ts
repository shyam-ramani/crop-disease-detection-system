import type {
  CausalAgentType,
  PrismaClient,
  RecommendationCategory,
  RecommendationPriority,
} from "@prisma/client";

export interface KnowledgeReferenceSeed {
  title: string;
  organization: string;
  url: string;
  publishedYear?: number;
  notes?: string;
}

export interface KnowledgeRecommendationSeed {
  title: string;
  category: RecommendationCategory;
  priority: RecommendationPriority;
  explanation: string;
  actionSteps: string[];
  safetyPrecautions: string[];
  limitations?: string;
  sourceTitle: string;
  sourceUrl: string;
  isVerified: boolean;
}

export interface KnowledgeRegionSeed {
  region: string;
  season?: string;
  guidanceNotes: string;
  regulatoryNote?: string;
  sourceTitle: string;
  sourceUrl: string;
  isVerified: boolean;
}

export interface DiseaseKnowledgeSeed {
  crop: "cotton" | "groundnut";
  diseaseKey: string;
  diseaseName: string;
  scientificName: string | null;
  causalAgentType: CausalAgentType;
  summary: string;
  symptoms: string[];
  affectedPlantParts: string[];
  causes: string;
  favorableConditions: string;
  preventionMethods: string[];
  inspectionGuidance: string[];
  treatmentLimitations: string[];
  isVerified: boolean;
  verifiedBy: string | null;
  lastVerifiedAt: Date | null;
  sources: KnowledgeReferenceSeed[];
  recommendations: KnowledgeRecommendationSeed[];
  regionalGuidance: KnowledgeRegionSeed[];
}

const TNAU_COTTON_SOURCE = {
  title: "TNAU Agritech Portal — Crop Protection: Diseases of Cotton",
  organization: "Tamil Nadu Agricultural University (TNAU)",
  url: "https://agritech.tnau.ac.in",
  notes: "Used for verified symptom patterns, sanitation, and integrated crop protection guidance.",
};

const TNAU_COTTON_PEST_SOURCE = {
  title: "TNAU Agritech Portal — Crop Protection: Cotton Pests (Leafhopper / Jassids)",
  organization: "Tamil Nadu Agricultural University (TNAU)",
  url: "https://agritech.tnau.ac.in",
  notes: "Used for jassid identification, ETL monitoring, and integrated pest management.",
};

const TNAU_GROUNDNUT_SOURCE = {
  title: "TNAU Agritech Portal — Crop Protection: Diseases of Groundnut",
  organization: "Tamil Nadu Agricultural University (TNAU)",
  url: "https://agritech.tnau.ac.in",
  notes: "Used for foliar leaf spot, rust, Alternaria blight, and rosette management guidance.",
};

const VERIFIED_DATE = new Date("2026-12-22T00:00:00.000Z");

export const DISEASE_KNOWLEDGE_SEED: DiseaseKnowledgeSeed[] = [
  // ===========================================================================
  // COTTON (10 ML Classes from ml/datasets/reports/label-mapping.md)
  // ===========================================================================
  {
    crop: "cotton",
    diseaseKey: "bacterial_blight",
    diseaseName: "Cotton Bacterial Blight (Angular Leaf Spot / Blackarm)",
    scientificName: "Xanthomonas citri pv. malvacearum",
    causalAgentType: "BACTERIAL",
    summary:
      "A bacterial infection that causes angular, vein-limited water-soaked lesions on leaves and dark lesions on stems and bolls.",
    symptoms: [
      "Small, dark-green water-soaked spots on the lower leaf surface that become angular between veins",
      "Blackening and necrosis along leaf veins accompanied by crinkling",
      "Dark brown to black elongated stem or twig lesions (blackarm) and sunken boll lesions",
    ],
    affectedPlantParts: ["Cotyledons", "Leaves", "Stems", "Branches", "Bolls"],
    causes:
      "Caused by seed-borne and residue-borne Xanthomonas bacteria spreading via rain splash, wind-driven moisture, and contaminated equipment.",
    favorableConditions:
      "Warm temperatures with frequent rain splashes, high relative humidity, and wet foliage.",
    preventionMethods: [
      "Use certified, disease-free, acid-delinted seed stocks",
      "Remove and destroy infected crop residues after harvest and follow crop rotation",
      "Avoid working inside the crop while foliage is wet to reduce mechanical bacterial spread",
    ],
    inspectionGuidance: [
      "Check the underside of leaves for angular water-soaked spots bounded by leaf veins",
      "Inspect main stems, fruiting branches, and bolls across multiple rows to determine true spread",
    ],
    treatmentLimitations: [
      "Bactericide or copper sprays require local agronomist confirmation and approved label rates",
      "A single leaf photo cannot distinguish localized leaf spotting from stem blackarm or boll rot",
    ],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_COTTON_SOURCE],
    recommendations: [
      {
        title: "Field Sanitation & Moisture Hygiene",
        category: "PREVENTION",
        priority: "HIGH",
        explanation:
          "Bacterial blight spreads rapidly in surface water film and persists on crop debris between seasons.",
        actionSteps: [
          "Avoid entering or cultivating infected rows while leaves are wet from rain or dew.",
          "Collect and destroy severely blighted fallen plant debris away from healthy plots.",
          "Plan certified acid-delinted seed sourcing and non-host rotation for the next season.",
        ],
        safetyPrecautions: [
          "Clean tools and boots after inspecting symptomatic rows before entering healthy fields.",
          "Do not apply unverified chemical mixes without state agricultural extension advice.",
        ],
        limitations:
          "Sanitation slows spread but will not cure already necrotic stem or boll tissue.",
        sourceTitle: TNAU_COTTON_SOURCE.title,
        sourceUrl: TNAU_COTTON_SOURCE.url,
        isVerified: true,
      },
      {
        title: "Scout Stems & Bolls Before Intervention",
        category: "MONITORING",
        priority: "HIGH",
        explanation:
          "Confirming whether infection is limited to leaves or has reached stems (blackarm) or bolls guides management priority.",
        actionSteps: [
          "Inspect 20–30 plants across different parts of the field for black stem streaks or sunken boll spots.",
          "Share clear leaf, stem, and boll photos with a local agronomy officer if multiple plants show symptoms.",
        ],
        safetyPrecautions: [
          "Follow only locally approved agricultural extension recommendations for any bactericide application.",
        ],
        sourceTitle: TNAU_COTTON_SOURCE.title,
        sourceUrl: TNAU_COTTON_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [
      {
        region: "India",
        season: "Kharif",
        guidanceNotes:
          "Adopt certified acid-delinted seed and cultivar tolerance recommended by state agricultural universities / ICAR-CICR.",
        regulatoryNote:
          "Consult local state department of agriculture or CIB&RC approved labels before applying any copper or bactericide formulation.",
        sourceTitle: TNAU_COTTON_SOURCE.title,
        sourceUrl: TNAU_COTTON_SOURCE.url,
        isVerified: true,
      },
    ],
  },
  {
    crop: "cotton",
    diseaseKey: "alternaria_leaf_spot",
    diseaseName: "Cotton Alternaria Leaf Spot",
    scientificName: "Alternaria macrospora",
    causalAgentType: "FUNGAL",
    summary:
      "A foliar fungal disease producing brown circular lesions with concentric target rings that can lead to defoliation.",
    symptoms: [
      "Small, pale to brown round or irregular spots on leaves",
      "Distinct concentric rings inside necrotic lesions that may coalesce into large blighted areas",
      "Brittle affected leaves that drop prematurely; dark depressed lesions may occur on bolls",
    ],
    affectedPlantParts: ["Leaves", "Bracts", "Bolls"],
    causes:
      "Fungal pathogen surviving on infected cotton debris and weed hosts, spread by wind and rain splash.",
    favorableConditions:
      "High humidity, warm wet weather, nutrient stress, or dense canopy shading lower leaves.",
    preventionMethods: [
      "Destroy infected plant debris and volunteer cotton plants after harvest",
      "Maintain balanced crop nutrition and avoid overcrowding so air circulates through the canopy",
    ],
    inspectionGuidance: [
      "Check lower and middle canopy leaves for concentric target-ring spots",
      "Distinguish fungal target rings from bacterial angular spots limited by veins",
    ],
    treatmentLimitations: [
      "Late-stage defoliated leaves cannot recover; fungicide use requires verified field scouting",
    ],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_COTTON_SOURCE],
    recommendations: [
      {
        title: "Residue Removal & Canopy Airflow Management",
        category: "PREVENTION",
        priority: "MEDIUM",
        explanation:
          "Alternaria inoculum overwinters on infected crop residues and thrives in humid lower canopies.",
        actionSteps: [
          "Remove severely affected fallen debris and eliminate alternate weed hosts around field bunds.",
          "Inspect lower foliage across multiple spots after rainy or humid spells.",
        ],
        safetyPrecautions: [
          "Do not burn residues where prohibited by local air-quality or agricultural regulations.",
          "Consult an agronomist before selecting protectant sprays.",
        ],
        sourceTitle: TNAU_COTTON_SOURCE.title,
        sourceUrl: TNAU_COTTON_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [
      {
        region: "India",
        season: "Kharif",
        guidanceNotes:
          "Monitor closely during boll formation under humid weather; verify potassium nutrition alongside fungal control.",
        sourceTitle: TNAU_COTTON_SOURCE.title,
        sourceUrl: TNAU_COTTON_SOURCE.url,
        isVerified: true,
      },
    ],
  },
  {
    crop: "cotton",
    diseaseKey: "fusarium_wilt",
    diseaseName: "Cotton Fusarium Wilt",
    scientificName: "Fusarium oxysporum f. sp. vasinfectum",
    causalAgentType: "FUNGAL",
    summary:
      "A soil-borne vascular wilt pathogen blocking water transport, causing yellowing, drooping, and internal stem browning.",
    symptoms: [
      "Yellowing and browning starting on lower leaves and cotyledons, followed by drooping and wilting",
      "Internal brown or black vascular streaks visible when splitting stems lengthwise near the base",
      "Plant stunting and premature opening of small bolls",
    ],
    affectedPlantParts: ["Roots", "Vascular Stem Tissue", "Leaves", "Bolls"],
    causes:
      "Soil-inhabiting fungus entering roots (often aided by root damage or nematodes) and colonizing xylem vessels.",
    favorableConditions:
      "Warm, lighter acidic soils, infected crop stubbles, and susceptible cotton cultivars.",
    preventionMethods: [
      "Practice deep summer ploughing and destroy infected crop roots and stubbles",
      "Rotate with non-host cereal crops and cultivate locally recommended wilt-resistant cultivars",
      "Support soil health using organic matter and approved biological seed treatments",
    ],
    inspectionGuidance: [
      "Leaf photos alone cannot confirm Fusarium wilt vs Verticillium wilt or water stress",
      "Split the lower stem carefully with a clean knife to check for dark vascular browning",
    ],
    treatmentLimitations: [
      "Foliar fungicide sprays are ineffective against systemic vascular soil fungi",
      "Confirmed infected soil patches require multi-season rotation and resistant varieties",
    ],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_COTTON_SOURCE],
    recommendations: [
      {
        title: "Verify Vascular Browning & Isolate Affected Patch",
        category: "MONITORING",
        priority: "HIGH",
        explanation:
          "Wilt symptoms on leaves resemble drought, root rot, and Verticillium wilt; stem splitting checks vascular discoloration.",
        actionSteps: [
          "Inspect wilted plants in the field and check the lower stem interior for dark vascular streaking.",
          "Sanitize cutting tools and avoid moving soil from wilted patches to healthy areas via machinery or flood water.",
        ],
        safetyPrecautions: [
          "Do not spray foliar chemicals hoping to cure vascular wilt without expert diagnosis.",
        ],
        limitations: "Requires physical stem and root inspection for confirmation.",
        sourceTitle: TNAU_COTTON_SOURCE.title,
        sourceUrl: TNAU_COTTON_SOURCE.url,
        isVerified: true,
      },
      {
        title: "Post-Harvest Stubble Destruction & Crop Rotation",
        category: "PREVENTION",
        priority: "MEDIUM",
        explanation:
          "Soil-borne Fusarium survives in debris for years, so interrupting host availability is key.",
        actionSteps: [
          "Uproot and destroy wilted plant stubbles after harvest rather than incorporating them untreated.",
          "Consult local extension specialists for wilt-resistant varieties and cereal rotation plans.",
        ],
        safetyPrecautions: [
          "Follow approved soil drench or biocontrol guidance only through qualified agricultural officers.",
        ],
        sourceTitle: TNAU_COTTON_SOURCE.title,
        sourceUrl: TNAU_COTTON_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [],
  },
  {
    crop: "cotton",
    diseaseKey: "verticillium_wilt",
    diseaseName: "Cotton Verticillium Wilt",
    scientificName: "Verticillium dahliae",
    causalAgentType: "FUNGAL",
    summary:
      "A soil-borne fungal vascular disease causing interveinal chlorosis ('tiger-stripe' mottling), leaf bronzing, and wilt.",
    symptoms: [
      "Bronzing of veins followed by interveinal yellowing and marginal leaf scorching",
      "Characteristic 'tiger-stripe' wedge patterns between veins on leaves during square/boll stages",
      "Pinkish-brown discoloration inside split stem tissue",
    ],
    affectedPlantParts: ["Roots", "Vascular Stems", "Leaves"],
    causes: "Soil-borne Verticillium fungus persisting via microsclerotia in soil and crop debris.",
    favorableConditions:
      "Cooler soil temperatures, excessive nitrogen, waterlogging, and repeated cotton monocropping.",
    preventionMethods: [
      "Rotate cotton with non-host cereal crops and remove post-harvest plant debris",
      "Avoid excessive nitrogen application and prevent prolonged field waterlogging",
    ],
    inspectionGuidance: [
      "Inspect middle and upper leaves for interveinal bronzing and check split lower stems for vascular discoloration",
    ],
    treatmentLimitations: [
      "Foliar sprays cannot eradicate established vascular wilt",
      "Offline model analysis noted confusion between Alternaria leaf spot and Verticillium wilt; verify in the field",
    ],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_COTTON_SOURCE],
    recommendations: [
      {
        title: "Avoid Waterlogging & Balance Nitrogen",
        category: "IRRIGATION",
        priority: "MEDIUM",
        explanation:
          "Excess soil moisture and high vegetative nitrogen increase Verticillium wilt stress.",
        actionSteps: [
          "Ensure drainage channels keep standing water away from the root zone.",
          "Inspect stem vascular tissue to distinguish Verticillium wilt from nutrient deficiency or Alternaria.",
          "Plan non-host cereal crop rotation and residue cleanup before next planting.",
        ],
        safetyPrecautions: [
          "Consult an agronomist before making fertilizer or chemical adjustments.",
        ],
        sourceTitle: TNAU_COTTON_SOURCE.title,
        sourceUrl: TNAU_COTTON_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [],
  },
  {
    crop: "cotton",
    diseaseKey: "curl_virus",
    diseaseName: "Cotton Leaf Curl Virus (CLCuV)",
    scientificName: "Cotton leaf curl Begomovirus (Whitefly-transmitted)",
    causalAgentType: "VIRAL",
    summary:
      "A viral disease vectored by whiteflies (Bemisia tabaci) causing leaf vein thickening, upward or downward curling, and cup-shaped enations.",
    symptoms: [
      "Thickening of leaf veins visible on the underside of leaves",
      "Upward or downward curling of leaf margins",
      "Leaf-like outgrowths (enations) under veins and severe plant stunting",
    ],
    affectedPlantParts: ["Leaves", "Shoots", "Whole Plant"],
    causes:
      "Begomovirus transmitted exclusively by the silverleaf/cotton whitefly vector and harbored by alternate weed hosts.",
    favorableConditions:
      "High whitefly populations, dry warm spells, late sowing, and weedy field margins.",
    preventionMethods: [
      "Cultivate tolerant/resistant cotton varieties recommended for your zone",
      "Keep field borders clear of alternate weed hosts and monitor whiteflies with yellow sticky traps",
      "Rogue out severely infected young plants early to curb vector spread",
    ],
    inspectionGuidance: [
      "Turn symptomatic leaves over to look for thickened dark veins or small enations and check for tiny whiteflies",
    ],
    treatmentLimitations: [
      "Fungicides and antibiotics do not cure viral diseases; management targets the whitefly vector and sanitation",
    ],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_COTTON_SOURCE],
    recommendations: [
      {
        title: "Monitor Whiteflies & Rogue Early Infected Plants",
        category: "MONITORING",
        priority: "HIGH",
        explanation:
          "Because CLCuV is viral and transmitted by whiteflies, controlling vector movement and removing early inoculum sources is critical.",
        actionSteps: [
          "Inspect the undersides of young leaves for whitefly adults and nymphs, and deploy yellow sticky traps.",
          "Uproot isolated heavily curled young seedlings and clear weed hosts around bunds.",
        ],
        safetyPrecautions: [
          "Never spray fungicides to treat a viral curl — they will not cure the virus.",
          "Consult local extension services for ETL-based vector control choices.",
        ],
        sourceTitle: TNAU_COTTON_SOURCE.title,
        sourceUrl: TNAU_COTTON_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [],
  },
  {
    crop: "cotton",
    diseaseKey: "herbicide_growth_damage",
    diseaseName: "Cotton Herbicide / Phytotoxicity Growth Damage",
    scientificName: null,
    causalAgentType: "ABIOTIC",
    summary:
      "Non-infectious abiotic injury from spray drift, herbicide carryover, or chemical misapplication causing distorted growth or uniform bleaching.",
    symptoms: [
      "Strap-shaped, cupped, or malformed young leaves and twisted petioles",
      "Uniform chlorotic margins, bleaching, or scorched droplets matching spray overlap or wind drift",
      "Damage concentrated along field borders or specific spray swaths rather than spreading progressively like a pathogen",
    ],
    affectedPlantParts: ["Growing Tips", "Young Leaves", "Shoots"],
    causes:
      "Herbicide spray drift (e.g., broadleaf hormone herbicides), tank-mix contamination, or soil residual carryover.",
    favorableConditions:
      "Spraying during windy conditions, improper sprayer cleaning, or excessive dosage.",
    preventionMethods: [
      "Calibrate and thoroughly triple-rinse sprayers before using them on cotton",
      "Avoid spraying herbicides in neighboring fields during windy conditions toward cotton",
    ],
    inspectionGuidance: [
      "Check field spatial patterns: drift injury drops off with distance from field edges or adjacent sprayed crops",
      "Verify recent spray records and inspect undersides of leaves to rule out whitefly virus or jassids",
    ],
    treatmentLimitations: [
      "Fungicides and bactericides cannot help abiotic chemical injury and may add stress",
    ],
    isVerified: true,
    verifiedBy: "TNAU Agritech & Label Mapping Audit",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_COTTON_PEST_SOURCE],
    recommendations: [
      {
        title: "Verify Spray History & Avoid Unnecessary Chemical Sprays",
        category: "MONITORING",
        priority: "MEDIUM",
        explanation:
          "Herbicide injury is non-infectious; applying fungicides will waste money and can worsen plant stress.",
        actionSteps: [
          "Review recent herbicide applications on this plot and neighboring fields within the past 1–3 weeks.",
          "Ensure adequate soil moisture and balanced nutrition to support new shoot recovery if injury is mild.",
          "Consult an agronomist before applying any foliar rescue inputs.",
        ],
        safetyPrecautions: [
          "Do not apply fungicides or bactericides for suspected herbicide drift.",
        ],
        sourceTitle: TNAU_COTTON_PEST_SOURCE.title,
        sourceUrl: TNAU_COTTON_PEST_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [],
  },
  {
    crop: "cotton",
    diseaseKey: "leaf_hopper_jassids",
    diseaseName: "Cotton Leafhopper / Jassid Injury (Hopper Burn)",
    scientificName: "Amrasca biguttula biguttula",
    causalAgentType: "PEST",
    summary:
      "Insect pest injury caused by sap-sucking leafhoppers (jassids), leading to downward leaf curling, marginal yellowing, and brick-red 'hopper burn'.",
    symptoms: [
      "Pale yellowing along tender leaf margins followed by downward curling (cupping)",
      "Brick-red or bronze leaf margin discoloration ('hopper burn') and brittle leaf edges",
      "Presence of pale-green nymphs scuttling sideways along veins on the underside of leaves",
    ],
    affectedPlantParts: ["Leaves", "Tender Shoots"],
    causes:
      "Sap feeding and toxic saliva injection by Amrasca biguttula biguttula nymphs and adults.",
    favorableConditions:
      "Lush succulent growth (excess nitrogen), dry warm intervals, and nearby alternate hosts like okra or brinjal.",
    preventionMethods: [
      "Grow hairy (hirsute) cotton varieties that physically deter jassid feeding",
      "Avoid excessive nitrogen fertilizer and clear alternate weed/crop hosts",
    ],
    inspectionGuidance: [
      "Count nymphs/adults on the undersides of upper/middle leaves across 20–50 plants to compare with Economic Threshold Level (ETL)",
    ],
    treatmentLimitations: [
      "Fungicides have no effect on insect pests; intervention should follow ETL scouting and approved IPM practices",
    ],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_COTTON_PEST_SOURCE],
    recommendations: [
      {
        title: "Check Leaf Undersides for Jassid Nymphs & ETL",
        category: "MONITORING",
        priority: "HIGH",
        explanation:
          "Treatment decisions for cotton jassids depend on actual pest population counts against threshold levels, not leaf color alone.",
        actionSteps: [
          "Gently turn over young leaves and inspect along veins for translucent green nymphs walking sideways.",
          "Check multiple rows across the field; TNAU guidelines cite roughly 1–2 jassids per leaf or grade-2 curling as the scouting threshold.",
          "Avoid excess nitrogen top-dressing that makes foliage overly succulent.",
        ],
        safetyPrecautions: [
          "Do not spray fungicides for jassid damage.",
          "Consult local agricultural extension services before choosing selective or botanical insecticides.",
        ],
        sourceTitle: TNAU_COTTON_PEST_SOURCE.title,
        sourceUrl: TNAU_COTTON_PEST_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [
      {
        region: "India",
        season: "Kharif",
        guidanceNotes:
          "Scout 50 leaves across the plot before deciding on ETL-based IPM intervention per TNAU/CICR advisories.",
        sourceTitle: TNAU_COTTON_PEST_SOURCE.title,
        sourceUrl: TNAU_COTTON_PEST_SOURCE.url,
        isVerified: true,
      },
    ],
  },
  {
    crop: "cotton",
    diseaseKey: "leaf_reddening",
    diseaseName: "Cotton Leaf Reddening (Mixed / Uncertain Stress)",
    scientificName: null,
    causalAgentType: "MIXED",
    summary:
      "A non-specific visual symptom class that can result from jassid feeding, magnesium/nitrogen deficiency, cold nights, waterlogging, or physiological maturity.",
    symptoms: [
      "Reddish, purplish, or bronze pigmentation spreading across cotton leaf blades or margins",
      "May occur with or without downward cupping or insect presence",
    ],
    affectedPlantParts: ["Leaves"],
    causes:
      "Multiple distinct factors (pest sucking injury, nutrient starvation, moisture stress, or cultivar senescence) produce red anthocyanin buildup.",
    favorableConditions:
      "Cool night temperatures, nutrient imbalances, root waterlogging, or heavy jassid populations.",
    preventionMethods: [
      "Scout leaves for jassid nymphs before assuming nutrient deficiency or disease",
      "Maintain soil drainage and balanced soil-test-based nutrition",
    ],
    inspectionGuidance: [
      "Inspect leaf undersides for jassids/aphids, inspect stems/roots for waterlogging, and check whether older vs young leaves redden first",
    ],
    treatmentLimitations: [
      "Per dataset audit notes, leaf_reddening is a mixed visual label; verified pathogen-specific treatment cannot be assigned without field confirmation",
    ],
    isVerified: false,
    verifiedBy: null,
    lastVerifiedAt: null,
    sources: [TNAU_COTTON_PEST_SOURCE],
    recommendations: [],
    regionalGuidance: [],
  },
  {
    crop: "cotton",
    diseaseKey: "leaf_variegation",
    diseaseName: "Cotton Leaf Variegation (Mixed / Uncertain Cause)",
    scientificName: null,
    causalAgentType: "MIXED",
    summary:
      "Patchy mosaic or uneven chlorotic coloration on leaves that may indicate genetic variegation, nutrient imbalance, early viral mosaic, or mite/sucking injury.",
    symptoms: [
      "Irregular pale-green, yellow, or white patches interspersed with normal green leaf tissue",
    ],
    affectedPlantParts: ["Leaves"],
    causes:
      "Can reflect benign genetic chimera, localized micronutrient shortage, or early viral/vector stress.",
    favorableConditions: "Variable depending on genetic vs nutritional or vector origin.",
    preventionMethods: ["Monitor whether new shoots also display stunting or vein distortion"],
    inspectionGuidance: [
      "Check whether variegation appears on one branch only (often physiological/genetic) or spreads across new leaves with whiteflies (possible virus)",
    ],
    treatmentLimitations: [
      "Mixed visual class with low dataset support; requires in-person agronomic inspection before any intervention",
    ],
    isVerified: false,
    verifiedBy: null,
    lastVerifiedAt: null,
    sources: [],
    recommendations: [],
    regionalGuidance: [],
  },
  {
    crop: "cotton",
    diseaseKey: "healthy",
    diseaseName: "Healthy Cotton Foliage",
    scientificName: "Gossypium spp.",
    causalAgentType: "HEALTHY",
    summary:
      "No visible foliar disease, pest burn, or viral curl symptoms detected on the leaf image.",
    symptoms: ["Uniform green leaf blade with intact margins and clear veins"],
    affectedPlantParts: ["Leaves"],
    causes: "No pathogen or pest damage identified in the submitted sample.",
    favorableConditions: "Well-drained soil, balanced nutrition, and routine pest monitoring.",
    preventionMethods: [
      "Continue weekly scouting across leaf undersides and bolls across different parts of the field",
      "Keep field bunds clear of weeds that harbor whiteflies and jassids",
    ],
    inspectionGuidance: [
      "Inspect multiple plants across the field periodically, as one healthy leaf photo does not guarantee the entire plot is symptom-free",
    ],
    treatmentLimitations: ["No treatment required for healthy tissue"],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_COTTON_SOURCE],
    recommendations: [
      {
        title: "Continue Routine Multi-Point Crop Scouting",
        category: "MONITORING",
        priority: "LOW",
        explanation:
          "Routine field checks detect early foliar spots or sucking pests well before crop yield is affected.",
        actionSteps: [
          "Inspect both upper and lower leaf surfaces on 15–20 plants across the field weekly.",
          "Maintain balanced irrigation and keep field edges weed-free.",
        ],
        safetyPrecautions: [
          "Avoid preventive chemical sprays when no pest or disease pressure is observed.",
        ],
        sourceTitle: TNAU_COTTON_SOURCE.title,
        sourceUrl: TNAU_COTTON_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [],
  },

  // ===========================================================================
  // GROUNDNUT (8 ML Classes from ml/datasets/reports/label-mapping.md)
  // ===========================================================================
  {
    crop: "groundnut",
    diseaseKey: "early_leaf_spot",
    diseaseName: "Groundnut Early Leaf Spot (Tikka Disease)",
    scientificName: "Passalora arachidicola (syn. Cercospora arachidicola)",
    causalAgentType: "FUNGAL",
    summary:
      "A widespread fungal foliar disease forming brown lesions surrounded by a prominent yellow halo, mainly visible on upper leaflet surfaces.",
    symptoms: [
      "Sub-circular to irregular dark-brown spots (1–10 mm) primarily on the upper leaflet surface",
      "Distinct bright yellow halo surrounding individual lesions",
      "Premature leaflet yellowing and defoliation when infection advances",
    ],
    affectedPlantParts: ["Leaves", "Petioles", "Stems"],
    causes:
      "Fungal spores surviving in infected groundnut crop residue and volunteer plants, spreading during humid rainy weather.",
    favorableConditions:
      "Warm temperatures, prolonged leaf wetness from rain or heavy dew, and continuous groundnut cropping.",
    preventionMethods: [
      "Destroy infected crop stubbles after harvest and avoid continuous groundnut monocropping",
      "Rotate with cereal crops or intercrop with compatible cereals/pulses as recommended locally",
      "Select regionally adapted tolerant groundnut varieties",
    ],
    inspectionGuidance: [
      "Examine both upper and lower leaflet surfaces across multiple plants to distinguish early leaf spot (bright yellow halo, upper surface) from late leaf spot or rust",
    ],
    treatmentLimitations: [
      "Offline model metrics show notable overlap between healthy foliage and mild early leaf spot; confirm yellow-halo lesions in person before spraying",
    ],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_GROUNDNUT_SOURCE],
    recommendations: [
      {
        title: "Verify Lesion Halos & Practice Crop Hygiene",
        category: "PREVENTION",
        priority: "HIGH",
        explanation:
          "Early leaf spot inoculum builds up on volunteer plants and crop debris and accelerates in humid canopies.",
        actionSteps: [
          "Inspect 20+ plants across the plot to verify brown upper-leaf spots with yellow halos.",
          "Remove volunteer groundnut plants and plan post-harvest residue destruction and cereal rotation.",
        ],
        safetyPrecautions: [
          "Consult a local agronomy extension specialist before starting any fungicide schedule.",
        ],
        sourceTitle: TNAU_GROUNDNUT_SOURCE.title,
        sourceUrl: TNAU_GROUNDNUT_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [
      {
        region: "India",
        season: "Kharif",
        guidanceNotes:
          "TNAU recommends crop rotation, residue sanitation, intercropping (e.g., green gram), and timely monitoring during rainy spells.",
        sourceTitle: TNAU_GROUNDNUT_SOURCE.title,
        sourceUrl: TNAU_GROUNDNUT_SOURCE.url,
        isVerified: true,
      },
    ],
  },
  {
    crop: "groundnut",
    diseaseKey: "late_leaf_spot",
    diseaseName: "Groundnut Late Leaf Spot (Tikka Disease)",
    scientificName: "Nothopassalora personata (syn. Cercosporidium personatum)",
    causalAgentType: "FUNGAL",
    summary:
      "A late-season fungal leaf spot characterized by darker, nearly black lesions concentrated on the underside of leaflets, causing rapid defoliation.",
    symptoms: [
      "Smaller (3–8 mm), dark brown to black circular lesions most prominent on the lower leaf surface",
      "Concentric tufts of dark fungal fruiting structures on lower surfaces; halo often faint or absent",
      "Heavy premature defoliation under severe pressure",
    ],
    affectedPlantParts: ["Leaves", "Petioles", "Stems", "Pegs"],
    causes:
      "Airborne and residue-borne fungal spores flourishing later in the growing cycle under high moisture.",
    favorableConditions:
      "High relative humidity (>80%), warm wet foliage, and late-season canopy closure.",
    preventionMethods: [
      "Remove and destroy infected crop residues after harvest and rotate with non-legume crops",
      "Plant tolerant cultivars suited to local agro-climatic conditions",
    ],
    inspectionGuidance: [
      "Flip leaflets over to check for dark black spots and tufted spore rings, and inspect for orange rust pustules occurring simultaneously",
    ],
    treatmentLimitations: [
      "Severe peg/stem weakening accelerates pod loss at harvest; confirm spread across the field with an expert",
    ],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_GROUNDNUT_SOURCE],
    recommendations: [
      {
        title: "Scout Lower Leaf Surfaces & Monitor Defoliation Risk",
        category: "MONITORING",
        priority: "HIGH",
        explanation:
          "Late leaf spot spores develop heavily on leaf undersides and frequently co-occur with groundnut rust.",
        actionSteps: [
          "Inspect lower leaflet surfaces across multiple locations in the field for black spots or co-occurring orange rust pustules.",
          "Consult local agricultural extension advisories promptly if defoliation is beginning before pod maturity.",
        ],
        safetyPrecautions: [
          "Use only locally approved fungicides and personal protective equipment as guided by extension personnel.",
        ],
        sourceTitle: TNAU_GROUNDNUT_SOURCE.title,
        sourceUrl: TNAU_GROUNDNUT_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [],
  },
  {
    crop: "groundnut",
    diseaseKey: "leaf_spot_combined",
    diseaseName: "Groundnut Leaf Spot Complex (Early / Late)",
    scientificName: "Passalora arachidicola / Nothopassalora personata",
    causalAgentType: "FUNGAL",
    summary:
      "Foliar Tikka leaf spot symptoms where early and late leaf spot lesions appear together or cannot be separated from a single image.",
    symptoms: [
      "Circular to irregular dark brown or black foliar spots with or without yellow halos",
      "Coalescing necrotic blotches causing leaflet drop",
    ],
    affectedPlantParts: ["Leaves", "Petioles", "Stems"],
    causes: "Mixed foliar infection by Cercospora / Passalora fungal pathogens.",
    favorableConditions: "Warm humid weather, frequent rainfall, and dense foliage.",
    preventionMethods: [
      "Follow integrated crop rotation, certified disease-free seed, and post-harvest debris sanitation",
    ],
    inspectionGuidance: [
      "Examine upper vs lower leaflet surfaces physically to tell whether yellow halos (early) or black lower-surface pustules (late) predominate",
    ],
    treatmentLimitations: ["Visual sub-type separation requires close underside inspection"],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_GROUNDNUT_SOURCE],
    recommendations: [
      {
        title: "Integrated Foliar Leaf Spot Scouting & Sanitation",
        category: "PREVENTION",
        priority: "MEDIUM",
        explanation:
          "Because early and late leaf spots require clean crop hygiene and timely monitoring, confirm field incidence across rows.",
        actionSteps: [
          "Inspect both sides of 20–30 leaflets across different field zones.",
          "Plan post-harvest residue destruction and non-host crop rotation for the upcoming cycle.",
        ],
        safetyPrecautions: [
          "Verify disease incidence with an agricultural officer before applying any foliar fungicide.",
        ],
        sourceTitle: TNAU_GROUNDNUT_SOURCE.title,
        sourceUrl: TNAU_GROUNDNUT_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [],
  },
  {
    crop: "groundnut",
    diseaseKey: "rust",
    diseaseName: "Groundnut Rust",
    scientificName: "Puccinia arachidis",
    causalAgentType: "FUNGAL",
    summary:
      "An aggressive fungal rust disease forming raised orange-to-reddish-brown spore pustules primarily on the underside of leaflets.",
    symptoms: [
      "Orange to reddish-brown powdery pustules (uredinia) mainly on the lower leaflet surface",
      "Upper leaf surface turns necrotic dark brown as leaflets shrivel, dry, and cling to plants",
    ],
    affectedPlantParts: ["Leaves", "Petioles", "Stems"],
    causes:
      "Wind-borne urediniospores of Puccinia arachidis multiplying rapidly in humid conditions.",
    favorableConditions:
      "High humidity, temperatures around 20–30°C, and continuous groundnut cultivation.",
    preventionMethods: [
      "Remove volunteer groundnut plants and crop debris after harvest",
      "Rotate with non-host cereal crops and use tolerant cultivars where available",
    ],
    inspectionGuidance: [
      "Check the lower leaflet surface with a hand lens or sunlight for raised powdery orange/brown pustules that rub off on fingers",
    ],
    treatmentLimitations: [
      "When rust occurs alongside leaf spots, defoliation can accelerate rapidly; timely expert verification is essential",
    ],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_GROUNDNUT_SOURCE],
    recommendations: [
      {
        title: "Verify Powdery Pustules & Consult Extension Advisories",
        category: "MONITORING",
        priority: "HIGH",
        explanation:
          "Rust spores spread long distances by wind and can dry foliage rapidly if co-occurring with leaf spot.",
        actionSteps: [
          "Check undersides of middle and lower leaves for powdery orange-rust pustules.",
          "Eliminate volunteer groundnut plants nearby and contact a local agronomist for approved control timing.",
        ],
        safetyPrecautions: [
          "Follow only locally registered agricultural extension recommendations for rust fungicides.",
        ],
        sourceTitle: TNAU_GROUNDNUT_SOURCE.title,
        sourceUrl: TNAU_GROUNDNUT_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [],
  },
  {
    crop: "groundnut",
    diseaseKey: "alternaria_leaf_spot",
    diseaseName: "Groundnut Alternaria Leaf Disease",
    scientificName: "Alternaria arachidis / Alternaria tenuissima",
    causalAgentType: "FUNGAL",
    summary:
      "Fungal blight and necrotic spotting on groundnut leaflets causing apical scorching, inward curling, and brittle foliage.",
    symptoms: [
      "Brown irregular lesions with yellow halos or light-to-dark brown blighting starting from leaflet tips",
      "Inward curling, ragged necrotic margins, and brittle dried leaves",
    ],
    affectedPlantParts: ["Leaves", "Leaflet Tips"],
    causes: "Necrotrophic Alternaria fungi colonizing stressed or wet groundnut foliage.",
    favorableConditions: "High humidity, crop stress, and prolonged surface wetness.",
    preventionMethods: [
      "Clear post-harvest debris and maintain balanced crop nutrition and moisture",
    ],
    inspectionGuidance: [
      "Check whether blighting starts at leaflet tips/margins rather than forming powdery orange rust pustules underneath",
    ],
    treatmentLimitations: [
      "Can visually resemble early leaf spot or drought tip scorch; inspect multiple leaves before treatment",
    ],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_GROUNDNUT_SOURCE],
    recommendations: [
      {
        title: "Scout Leaflet Margins & Check Crop Stress Factors",
        category: "MONITORING",
        priority: "MEDIUM",
        explanation:
          "Alternaria blight often establishes on stressed tissue or wet canopies and overlaps visually with leaf spots.",
        actionSteps: [
          "Inspect affected rows for tip scorching vs circular Tikka spots across multiple plants.",
          "Clear infected crop residues after harvest.",
        ],
        safetyPrecautions: [
          "Confirm diagnosis with an agricultural officer before applying foliar sprays.",
        ],
        sourceTitle: TNAU_GROUNDNUT_SOURCE.title,
        sourceUrl: TNAU_GROUNDNUT_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [],
  },
  {
    crop: "groundnut",
    diseaseKey: "rosette_virus",
    diseaseName: "Groundnut Rosette Disease (Virus)",
    scientificName: "Groundnut rosette virus complex (Aphid-transmitted)",
    causalAgentType: "VIRAL",
    summary:
      "A severe aphid-transmitted viral complex causing pronounced plant stunting, leaf chlorosis or mosaic mottling, and tightly rosetted shoots.",
    symptoms: [
      "Tightly clustered, reduced, twisted young leaflets giving a bushy 'rosette' appearance",
      "Yellowish chlorosis or green mosaic mottling and shortened internodes (severe stunting)",
      "Infected young plants produce few or no pods",
    ],
    affectedPlantParts: ["Shoots", "Leaves", "Whole Plant"],
    causes:
      "Viral complex transmitted by groundnut aphids (Aphis craccivora), often persisting via volunteer plants.",
    favorableConditions:
      "Late or wide-spaced planting, dry spells favoring aphid buildup, and nearby volunteer groundnut hosts.",
    preventionMethods: [
      "Practice early synchronized sowing at recommended plant spacing",
      "Rogue and destroy rosette-infected plants early and remove volunteer groundnut plants",
      "Use locally recommended rosette-tolerant cultivars",
    ],
    inspectionGuidance: [
      "Inspect shoot tips for stunted clustered growth and look under stems/young leaves for dark aphids",
    ],
    treatmentLimitations: [
      "Fungicides cannot cure viral infections; management relies on roguing, spacing, resistant varieties, and aphid control",
      "Small training sample support (15 test images); confirm symptoms visually with an agronomist",
    ],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_GROUNDNUT_SOURCE],
    recommendations: [
      {
        title: "Scout for Aphids & Rogue Early Infected Plants",
        category: "MONITORING",
        priority: "HIGH",
        explanation:
          "Because Groundnut Rosette is viral and spread by aphids, stopping vector spread protects neighboring healthy plants.",
        actionSteps: [
          "Inspect shoot tips and undersides of young leaves for aphid colonies.",
          "Uproot and safely dispose of severely stunted, rosetted early plants to reduce secondary spread.",
        ],
        safetyPrecautions: [
          "Never spray fungicides to treat a viral disease.",
          "Consult agricultural extension officers for locally approved aphid management options.",
        ],
        sourceTitle: TNAU_GROUNDNUT_SOURCE.title,
        sourceUrl: TNAU_GROUNDNUT_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [],
  },
  {
    crop: "groundnut",
    diseaseKey: "nutrition_deficiency",
    diseaseName: "Groundnut Nutrient Deficiency (Abiotic)",
    scientificName: null,
    causalAgentType: "NUTRIENT",
    summary:
      "Non-infectious physiological yellowing, interveinal chlorosis, or purpling linked to macro- or micronutrient deficiencies (e.g., iron, nitrogen, magnesium, potassium) or root nodulation stress.",
    symptoms: [
      "Uniform yellowing of older leaves (nitrogen) or interveinal chlorosis on young upper leaves (iron/zinc)",
      "Lack of fungal spores, bacterial ooze, or insect colonies on leaf undersides",
    ],
    affectedPlantParts: ["Leaves", "Root Nodules"],
    causes:
      "Low soil nutrient availability, high soil pH (iron chlorosis), waterlogging, or poor Rhizobium nodulation.",
    favorableConditions:
      "Calcareous alkaline soils, leached sandy soils, or poorly drained patches.",
    preventionMethods: [
      "Base fertilizer and micronutrient applications on soil testing rather than visual guesswork",
      "Ensure soil drainage and healthy Rhizobium seed inoculation at sowing",
    ],
    inspectionGuidance: [
      "Note whether yellowing begins on young upper leaves (immobile micronutrients like iron) vs older lower leaves (mobile nutrients like nitrogen)",
      "Uproot a plant carefully to verify healthy pink nitrogen-fixing nodules and rule out root rot",
    ],
    treatmentLimitations: [
      "Image analysis cannot determine exact missing soil nutrients or soil pH; fungicides will not cure nutrient stress",
    ],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_GROUNDNUT_SOURCE],
    recommendations: [
      {
        title: "Verify Soil Fertility & Root Nodulation Before Applying Inputs",
        category: "NUTRITION",
        priority: "MEDIUM",
        explanation:
          "Different nutrient deficiencies require completely different soil/foliar corrections, so confirming soil status avoids waste.",
        actionSteps: [
          "Check whether chlorosis affects young top leaves or older bottom leaves, and inspect roots for active pink nodules.",
          "Collect a soil sample or consult a local agricultural officer before applying micronutrient or fertilizer corrections.",
        ],
        safetyPrecautions: [
          "Do not spray fungicides or pesticides for suspected nutrient deficiency.",
        ],
        sourceTitle: TNAU_GROUNDNUT_SOURCE.title,
        sourceUrl: TNAU_GROUNDNUT_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [],
  },
  {
    crop: "groundnut",
    diseaseKey: "healthy",
    diseaseName: "Healthy Groundnut Foliage",
    scientificName: "Arachis hypogaea",
    causalAgentType: "HEALTHY",
    summary:
      "No visible leaf spot, rust pustules, rosette curling, or severe nutrient chlorosis detected.",
    symptoms: ["Healthy green leaflets with clean upper and lower surfaces"],
    affectedPlantParts: ["Leaves"],
    causes: "No pathogen or abiotic foliar disorder identified in the submitted photo.",
    favorableConditions:
      "Well-drained soils, balanced calcium/micronutrients, and routine scouting.",
    preventionMethods: [
      "Continue inspecting both upper and lower leaflet surfaces weekly, especially during rainy spells",
    ],
    inspectionGuidance: [
      "Check several rows across the field periodically, paying attention to lower leaf surfaces for early leaf spot or rust",
    ],
    treatmentLimitations: ["No treatment required for healthy tissue"],
    isVerified: true,
    verifiedBy: "TNAU Agritech Reference Mapping",
    lastVerifiedAt: VERIFIED_DATE,
    sources: [TNAU_GROUNDNUT_SOURCE],
    recommendations: [
      {
        title: "Maintain Weekly Leaf Spot & Rust Scouting",
        category: "MONITORING",
        priority: "LOW",
        explanation:
          "Checking undersides of lower leaflets catches Tikka leaf spot and rust early.",
        actionSteps: [
          "Inspect 15–20 plants across the plot weekly, checking lower leaflet surfaces.",
          "Keep field borders free of volunteer groundnut plants and weeds.",
        ],
        safetyPrecautions: ["Avoid unnecessary preventive sprays when the crop shows no symptoms."],
        sourceTitle: TNAU_GROUNDNUT_SOURCE.title,
        sourceUrl: TNAU_GROUNDNUT_SOURCE.url,
        isVerified: true,
      },
    ],
    regionalGuidance: [],
  },
];

export async function seedDiseaseKnowledge(prisma: PrismaClient): Promise<number> {
  for (const entry of DISEASE_KNOWLEDGE_SEED) {
    const record = await prisma.diseaseKnowledge.upsert({
      where: {
        crop_diseaseKey: {
          crop: entry.crop,
          diseaseKey: entry.diseaseKey,
        },
      },
      update: {
        diseaseName: entry.diseaseName,
        scientificName: entry.scientificName,
        causalAgentType: entry.causalAgentType,
        summary: entry.summary,
        symptoms: entry.symptoms,
        affectedPlantParts: entry.affectedPlantParts,
        causes: entry.causes,
        favorableConditions: entry.favorableConditions,
        preventionMethods: entry.preventionMethods,
        inspectionGuidance: entry.inspectionGuidance,
        treatmentLimitations: entry.treatmentLimitations,
        isVerified: entry.isVerified,
        verifiedBy: entry.verifiedBy,
        lastVerifiedAt: entry.lastVerifiedAt,
      },
      create: {
        crop: entry.crop,
        diseaseKey: entry.diseaseKey,
        diseaseName: entry.diseaseName,
        scientificName: entry.scientificName,
        causalAgentType: entry.causalAgentType,
        summary: entry.summary,
        symptoms: entry.symptoms,
        affectedPlantParts: entry.affectedPlantParts,
        causes: entry.causes,
        favorableConditions: entry.favorableConditions,
        preventionMethods: entry.preventionMethods,
        inspectionGuidance: entry.inspectionGuidance,
        treatmentLimitations: entry.treatmentLimitations,
        isVerified: entry.isVerified,
        verifiedBy: entry.verifiedBy,
        lastVerifiedAt: entry.lastVerifiedAt,
      },
    });

    await prisma.diseaseReference.deleteMany({
      where: { diseaseKnowledgeId: record.id },
    });
    if (entry.sources.length > 0) {
      await prisma.diseaseReference.createMany({
        data: entry.sources.map((src) => ({
          diseaseKnowledgeId: record.id,
          title: src.title,
          organization: src.organization,
          url: src.url,
          publishedYear: src.publishedYear ?? null,
          notes: src.notes ?? null,
        })),
      });
    }

    await prisma.diseaseRecommendationTemplate.deleteMany({
      where: { diseaseKnowledgeId: record.id },
    });
    if (entry.recommendations.length > 0) {
      await prisma.diseaseRecommendationTemplate.createMany({
        data: entry.recommendations.map((rec) => ({
          diseaseKnowledgeId: record.id,
          title: rec.title,
          category: rec.category,
          priority: rec.priority,
          explanation: rec.explanation,
          actionSteps: rec.actionSteps,
          safetyPrecautions: rec.safetyPrecautions,
          limitations: rec.limitations ?? null,
          sourceTitle: rec.sourceTitle,
          sourceUrl: rec.sourceUrl,
          isVerified: rec.isVerified,
          lastVerifiedAt: rec.isVerified ? VERIFIED_DATE : null,
        })),
      });
    }

    for (const reg of entry.regionalGuidance) {
      await prisma.regionalDiseaseGuidance.upsert({
        where: {
          diseaseKnowledgeId_region: {
            diseaseKnowledgeId: record.id,
            region: reg.region,
          },
        },
        update: {
          season: reg.season ?? null,
          guidanceNotes: reg.guidanceNotes,
          regulatoryNote: reg.regulatoryNote ?? null,
          sourceTitle: reg.sourceTitle,
          sourceUrl: reg.sourceUrl,
          isVerified: reg.isVerified,
        },
        create: {
          diseaseKnowledgeId: record.id,
          region: reg.region,
          season: reg.season ?? null,
          guidanceNotes: reg.guidanceNotes,
          regulatoryNote: reg.regulatoryNote ?? null,
          sourceTitle: reg.sourceTitle,
          sourceUrl: reg.sourceUrl,
          isVerified: reg.isVerified,
        },
      });
    }
  }

  return DISEASE_KNOWLEDGE_SEED.length;
}
