#!/usr/bin/env python3
"""
Product Matching & Global ID Assignment - Solution Template

This template provides a starting structure for the take-home assignment.
You can use this as a foundation and extend it with your own implementation.
"""

import pandas as pd
import json
import re
from typing import Dict, List, Tuple, Optional, Set
from dataclasses import dataclass
from collections import defaultdict
import argparse
import logging
from itertools import combinations

import Levenshtein

def approx_equal(str1: str, str2: str, threshold: float = 0.95) -> bool:
    """
    Approximate match using Levenshtein ratio.
    threshold ∈ [0,1] → how strict the match is.
    """
    # --- Exact equality shortcut ---
    if str1 == str2:
        return True

    # --- Integer strict check ---
    try:
        ai, bi = int(float(str1)), int(float(str2))
        # if threshold==0.5:
        #     print(ai, bi)
        return ai == bi   # only exact match counts
    except (ValueError, TypeError):
        pass

    # --- String fuzzy match ---
    

    if not str1 or not str2:
        return False
    ratio = Levenshtein.ratio(str(str1).lower(), str(str2).lower())
    if str1==str2 and ratio<threshold:
        print(str1, str2)
    return ratio >= threshold



# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)



@dataclass
class ProductSpecs:
    """Standardized product specifications"""
    brand: str
    model: str
    category: str
    core_specs: Dict[str, Dict[str, str]]  # Key specifications (storage, screen_size, etc.)
    cosmetic_specs: Dict[str, str]  # Cosmetic attributes (color, finish, etc.)

class ProductNormalizer:
    """Handles product name and specification normalization"""
    
    def __init__(self):
        self.brand_mappings = {
            # Laptops
            'apple': 'Apple',
            'macbook': 'Apple',
            'dell': 'Dell',
            'alienware': 'Dell',
            'lenovo': 'Lenovo',
            'thinkpad': 'Lenovo',
            'ideapad': 'Lenovo',
            'hp': 'HP',
            'hewlett packard': 'HP',
            'hewlett-packard': 'HP',
            'asus': 'Asus',
            'acer': 'Acer',
            'msi': 'MSI',
            'microsoft': 'Microsoft',
            'surface': 'Microsoft',
            'samsung': 'Samsung',
            'lg': 'LG',

            # TVs
            'samsung': 'Samsung',
            'lg': 'LG',
            'sony': 'Sony',
            'panasonic': 'Panasonic',
            'toshiba': 'Toshiba',
            'tcl': 'TCL',
            'hisense': 'Hisense',
            'philips': 'Philips',
            'sharp': 'Sharp',
            'vu': 'Vu',
            'oneplus': 'OnePlus',
            'xiaomi': 'Xiaomi',
            'mi': 'Xiaomi',
            'redmi': 'Xiaomi',
        }


        self.core_key_specs = {
            'laptop': {
                "processor": {"brand": None, "model": None},
                "memory": {"ram_gb": None},
                "storage": {"capacity_gb": None, "type": None},
                "display": {"size_inches": None, "resolution": None, "resolution_width": None, "resolution_height": None},
                "graphics": {"type": None, "model": None},
            },
            'tv': {
                "display": {
                    "size_inches": None,
                    "resolution": None,
                    "resolution_width": None,
                    "resolution_height": None,
                    "panel_type": None,           # LED / OLED / QLED / etc.
                    "refresh_rate_hz": None,
                    "hdr_type": None              # HDR10 / Dolby Vision / etc.
                },
                "smart_features": {
                    "smart_tv": None,             # Yes/No
                    "operating_system": None      # Android TV, Tizen, WebOS...
                },
                "ports": {
                    "hdmi_ports": None,
                    "usb_ports": None
                },
                "audio": {
                    "speaker_output_watts": None,
                    "audio_technology": None      # Dolby, DTS, etc.
                }
            }
        }
    
    def normalize_brand(self, brand: str) -> str:
        """Normalize brand names"""
        if not isinstance(brand, str):
            return "Unknown"
        
        brand_clean = brand.strip().lower()
        return self.brand_mappings.get(brand_clean, brand.title())
    

    def extract_specs_from_json(self, specs_json: str, features_json: str, category: str) -> Tuple[Dict, Dict]:
        """Extract core and cosmetic specs from specifications and features JSON"""

        try:
            specifications = json.loads(specs_json) if isinstance(specs_json, str) else specs_json or {}
            features = json.loads(features_json) if isinstance(features_json, str) else features_json or []
        except (json.JSONDecodeError, TypeError):
            specifications, features = {}, []

        if isinstance(specifications, list):
            merged = {}
            for item in specifications:
                if isinstance(item, dict):
                    merged.update(item)
            specifications = merged

        if not isinstance(features, list):
            features = []

        def norm_key(k): 
            return str(k).strip().lower().replace(" ", "_")

        def norm_val(v):
            if v is None:
                return ""
            return str(v).strip().lower()

        # --- Step 1: Get schema for the category ---
        category_schema = self.core_key_specs.get(category, {})

        # Initialize core_specs and cosmetic_specs
        core_specs = {cat: {f: "" for f in fields} for cat, fields in category_schema.items()}
        cosmetic_specs = {cat: {} for cat in category_schema.keys()}

        # --- Step 2: Populate from specifications JSON ---
        for k, v in specifications.items():
            nk = norm_key(k)

            if isinstance(v, dict):
                # Nested dict → map subkeys
                for subk, subv in v.items():
                    nsubk, nsubv = norm_key(subk), norm_val(subv)
                    for cat, fields in category_schema.items():
                        if nk == cat and nsubk in fields:
                            core_specs[cat][nsubk] = nsubv
                        else:
                            cosmetic_specs[cat][nsubk] = nsubv
            else:
                nv = norm_val(v)
                placed = False
                for cat, fields in category_schema.items():
                    if nk in fields:
                        core_specs[cat][nk] = nv
                        placed = True
                        break
                if not placed:
                    # dump unmatched into cosmetic
                    for cat in cosmetic_specs.keys():
                        cosmetic_specs[cat][nk] = nv

        # --- Step 3: NLP heuristic filling from features ---
        for feat in features:
            f = feat.lower()

            if category == "laptop":
                # Memory
                if ("gb" in f or "ram" in f) and not core_specs["memory"].get("ram_gb"):
                    m = re.search(r"(\d+)\s*gb", f)
                    if m:
                        core_specs["memory"]["ram_gb"] = m.group(1)

                # Storage
                if ("ssd" in f or "hdd" in f) and not core_specs["storage"].get("type"):
                    if "ssd" in f:
                        core_specs["storage"]["type"] = "ssd"
                    elif "hdd" in f:
                        core_specs["storage"]["type"] = "hdd"
                if ("gb" in f or "tb" in f) and not core_specs["storage"].get("capacity_gb"):
                    m = re.search(r"(\d+)\s*tb", f)
                    if m:
                        core_specs["storage"]["capacity_gb"] = str(int(m.group(1)) * 1024)
                    else:
                        m = re.search(r"(\d+)\s*gb", f)
                        if m:
                            core_specs["storage"]["capacity_gb"] = m.group(1)

                # Display resolution
                if "x" in f and not core_specs["display"].get("resolution_width"):
                    m = re.search(r"(\d+)\s*[x×]\s*(\d+)", f)
                    if m:
                        core_specs["display"]["resolution_width"] = m.group(1)
                        core_specs["display"]["resolution_height"] = m.group(2)
                        core_specs["display"]["resolution"] = f

                # Processor
                if "intel" in f or "amd" in f:
                    if not core_specs["processor"].get("brand"):
                        if "intel" in f:
                            core_specs["processor"]["brand"] = "intel"
                        elif "amd" in f:
                            core_specs["processor"]["brand"] = "amd"
                    m = re.search(r"(i3|i5|i7|i9|ryzen\s*\d+)", f)
                    if m and not core_specs["processor"].get("model"):
                        core_specs["processor"]["model"] = m.group(1)

            elif category == "tv":
                # Display size
                if "inch" in f and not core_specs["display"].get("size_inches"):
                    m = re.search(r"(\d+(\.\d+)?)\s*inch", f)
                    if m:
                        core_specs["display"]["size_inches"] = m.group(1)

                # Resolution
                if "x" in f and not core_specs["display"].get("resolution_width"):
                    m = re.search(r"(\d+)\s*[x×]\s*(\d+)", f)
                    if m:
                        core_specs["display"]["resolution_width"] = m.group(1)
                        core_specs["display"]["resolution_height"] = m.group(2)
                        core_specs["display"]["resolution"] = f

                # Panel type
                if any(word in f for word in ["oled", "qled", "led"]) and not core_specs["display"].get("panel_type"):
                    if "oled" in f:
                        core_specs["display"]["panel_type"] = "oled"
                    elif "qled" in f:
                        core_specs["display"]["panel_type"] = "qled"
                    else:
                        core_specs["display"]["panel_type"] = "led"

                # Smart features
                if any(word in f for word in ["android", "tizen", "webos"]):
                    if not core_specs["smart_features"].get("operating_system"):
                        if "android" in f:
                            core_specs["smart_features"]["operating_system"] = "android tv"
                        elif "tizen" in f:
                            core_specs["smart_features"]["operating_system"] = "tizen"
                        elif "webos" in f:
                            core_specs["smart_features"]["operating_system"] = "webos"
                if "smart" in f and not core_specs["smart_features"].get("smart_tv"):
                    core_specs["smart_features"]["smart_tv"] = "yes"

        return core_specs, cosmetic_specs

    
    def normalize_product_name(self, name: str) -> str:
        """Normalize product names for better matching"""
        if not name:
            return ""

        # lowercase
        normalized = name.lower()

        # remove extra whitespace
        normalized = " ".join(normalized.split())

        # replace common variants
        replacements = {
            "inches": "inch",
            "in.": "inch",
            '"': " inch",
            "’": "", "”": "",
            "gb ": "gb ",  # keep gb consistent
            "ssd drive": "ssd",
            "hdd drive": "hdd",
            " tv": " television",
        }
        for k, v in replacements.items():
            normalized = normalized.replace(k, v)

        # unify separators (e.g. MacBook-Air → macbook air)
        normalized = re.sub(r"[-_/]", " ", normalized)

        # remove non-alphanumeric characters except space and inch marker
        normalized = re.sub(r"[^a-z0-9 ]+", "", normalized)

        # collapse multiple spaces
        normalized = " ".join(normalized.split())

        return normalized.strip()


class GPIDGenerator:
    """Main class for generating Global Product IDs"""
    
    def __init__(self):
        self.normalizer = ProductNormalizer()
        self.similarity_threshold = 0.8  # Adjust as needed
        self.brand_mappings = {
            # Laptops
            'apple': 'Apple',
            'macbook': 'Apple',
            'dell': 'Dell',
            'alienware': 'Dell',
            'lenovo': 'Lenovo',
            'thinkpad': 'Lenovo',
            'ideapad': 'Lenovo',
            'hp': 'HP',
            'hewlett packard': 'HP',
            'hewlett-packard': 'HP',
            'asus': 'Asus',
            'acer': 'Acer',
            'msi': 'MSI',
            'microsoft': 'Microsoft',
            'surface': 'Microsoft',
            'samsung': 'Samsung',
            'lg': 'LG',

            # TVs
            'samsung': 'Samsung',
            'lg': 'LG',
            'sony': 'Sony',
            'panasonic': 'Panasonic',
            'toshiba': 'Toshiba',
            'tcl': 'TCL',
            'hisense': 'Hisense',
            'philips': 'Philips',
            'sharp': 'Sharp',
            'vu': 'Vu',
            'oneplus': 'OnePlus',
            'xiaomi': 'Xiaomi',
            'mi': 'Xiaomi',
            'redmi': 'Xiaomi',
        }
        self.core_key_specs = {
            'laptop': {
                "processor": {"brand": None, "model": None},
                "memory": {"ram_gb": None},
                "storage": {"capacity_gb": None, "type": None},
                "display": {"size_inches": None, "resolution": None, "resolution_width": None, "resolution_height": None},
                "graphics": {"type": None, "model": None},
            },
            'tv': {
                "display": {
                    "size_inches": None,
                    "resolution": None,
                    "resolution_width": None,
                    "resolution_height": None,
                    "panel_type": None,           # LED / OLED / QLED / etc.
                    "refresh_rate_hz": None,
                    "hdr_type": None              # HDR10 / Dolby Vision / etc.
                },
                "smart_features": {
                    "smart_tv": None,             # Yes/No
                    "operating_system": None      # Android TV, Tizen, WebOS...
                },
                "ports": {
                    "hdmi_ports": None,
                    "usb_ports": None
                },
                "audio": {
                    "speaker_output_watts": None,
                    "audio_technology": None      # Dolby, DTS, etc.
                }
            }
        }
        
    def calculate_similarity(self, product1: ProductSpecs, product2: ProductSpecs) -> float:
        """Calculate similarity score between two products"""

        # Check if same brand and model (hard constraint)
        if product1.brand != product2.brand:
            return 0.0

        if product1.model != product2.model:
            return 0.0
        
        # if product1.model=="5400":
        #     print("hello")

        # Compare core specifications
        specs1 = product1.core_specs
        specs2 = product2.core_specs

        if not specs1 or not specs2:
            return 0.0  # no reliable data

        # collect common keys
        keys = set(specs1.keys()) & set(specs2.keys())
        if not keys:
            return 0.0
        
        # --- STRICT CHECK: key specs must match ---
        for category, fields in self.core_key_specs.items():
            v1_cat, v2_cat = specs1.get(category), specs2.get(category)
            if not isinstance(v1_cat, dict) or not isinstance(v2_cat, dict):
                continue
            for field in fields.keys():
                v1 = v1_cat.get(field)
                v2 = v2_cat.get(field)
                if field=='resolution_width' and product1.model == "5400":
                        print(v1, v2)
                        
                if not approx_equal(v1, v2):
                    
                    # mismatch in a truly key spec → reject                  
                    return 0.0
                if field=='resolution_width' and product1.model == "5400":
                        print(v1, v2)

        # print(specs1)
        # print(specs2)
        matches = 0
        
        for k in keys:
            cumulative_sub_match = 0
            cumulative_keys = 0
            v1, v2 = specs1.get(k), specs2.get(k)
            
            # If both values are dicts → compare their overlap
            if isinstance(v1, dict) and isinstance(v2, dict):
                sub_keys = set(v1.keys()) & set(v2.keys())
                if not sub_keys:
                    continue
                # sub_matches = sum(1 for sk in sub_keys if v1.get(sk) == v2.get(sk) and v1.get(sk) != '' and v2.get(sk) != '')
                sub_matches = sum(1 for sk in sub_keys if approx_equal(v1.get(sk), v2.get(sk)))
                cumulative_sub_match+=sub_matches
                cumulative_keys+=sum(1 for sk in sub_keys if v1.get(sk) != '' and v2.get(sk) != '')
                # for sk in sub_keys:
                #     if v1.get(sk) == v2.get(sk):
                #         #print(v1[sk], v2[sk])
                # if sub_matches >= 0.8*len(sub_keys):  # all matching
                #     matches += 0
                # elif sub_matches >= len(sub_keys)/2.0:
                #     for sk in sub_keys:
                #         if v1.get(sk) != v2.get(sk) and v1.get(sk) != '' and v2.get(sk) != '':
                #             # print(sk, v1[sk], v2[sk])
                #             pass
                    # print('\n')

                if cumulative_sub_match >= 0.5*cumulative_keys:  # all matching
                    matches += 1
            
            # If both are scalars → direct comparison
            elif v1 == v2:
                matches += 1

            

        
        similarity = matches/len(keys)

        return similarity

    
    def should_group_products(self, product1: ProductSpecs, product2: ProductSpecs) -> bool:
        """Determine if two products should have the same GPID"""
        similarity = self.calculate_similarity(product1, product2)
        return similarity >= self.similarity_threshold
    
    def generate_gpids(self, products_df: pd.DataFrame) -> Dict[str, str]:
        """Generate GPID mappings for all products"""
        logger.info(f"Processing {len(products_df)} products for GPID generation")
        
        # Convert products to standardized format
        standardized_products = {}
        for idx, row in products_df.iterrows():
            #print(idx)
            product_id = row['product_id']
            
            # Extract and normalize specifications
            core_specs, cosmetic_specs = self.normalizer.extract_specs_from_json(
                row.get('specifications', '{}'), 
                row.get('features', '{}'),
                row.get('sub_category', '').lower()
            )
            
            standardized_products[product_id] = ProductSpecs(
                brand=self.normalizer.normalize_brand(row.get('brand', '')),
                model=row.get('model', ''),
                category=row.get('sub_category', ''),
                core_specs=core_specs,
                cosmetic_specs=cosmetic_specs
            )
        
        # Group similar products
        product_groups = self._group_similar_products(standardized_products)
        
        # Generate GPIDs
        gpid_mappings = self._assign_gpids(product_groups)
        
        logger.info(f"Generated {len(set(gpid_mappings.values()))} unique GPIDs for {len(gpid_mappings)} products")
        
        return gpid_mappings
    
    def generate_variant_ids(self, products_df: pd.DataFrame, gpid_mappings: Dict[str, str]) -> Dict[str, str]:
        """BONUS: Generate Variant ID mappings within GPID groups"""
        logger.info("Generating Variant IDs for cosmetic variations...")
        
        variant_mappings = {}
        variant_counter = 1
        
        # Group products by GPID
        gpid_groups = defaultdict(list)
        for product_id, gpid in gpid_mappings.items():
            gpid_groups[gpid].append(product_id)
        
        # Within each GPID, group by cosmetic attributes
        for gpid, product_ids in gpid_groups.items():
            cosmetic_groups = defaultdict(list)
            
            for product_id in product_ids:
                # Find the product row
                product_row = products_df[products_df['product_id'] == product_id].iloc[0]
                
                # TODO: Create cosmetic signature (color, finish, style, etc.)
                cosmetic_signature = self._create_cosmetic_signature(product_row)
                cosmetic_groups[cosmetic_signature].append(product_id)
            
            # Assign variant IDs to cosmetic groups
            for cosmetic_signature, variant_product_ids in cosmetic_groups.items():
                variant_id = f"VARIANT_{variant_counter:06d}"
                for product_id in variant_product_ids:
                    variant_mappings[product_id] = variant_id
                variant_counter += 1
        
        logger.info(f"Generated {len(set(variant_mappings.values()))} unique Variant IDs")
        return variant_mappings
    
    def _create_cosmetic_signature(self, product_row) -> str:
        """Create a signature for cosmetic attributes"""
        # TODO: Implement cosmetic signature creation
        # Consider: color, finish, style, condition, etc.
        
        signature_parts = []
        
        # Add color if available
        if pd.notna(product_row.get('color')):
            signature_parts.append(f"color:{product_row['color'].lower().strip()}")
        
        # Add condition if available  
        if pd.notna(product_row.get('condition')):
            signature_parts.append(f"condition:{product_row['condition'].lower().strip()}")
        
        # TODO: Add more cosmetic attributes
        # Extract from specifications/features if needed
        
        return '|'.join(signature_parts) if signature_parts else 'default'
    
    def _group_similar_products(self, products: Dict[str, ProductSpecs], spec_match_threshold: float = 0.8) -> List[Set[str]]:
        """Group products using strict category+brand+model, then split by flat spec similarity"""

        # Step 1: Group strictly by category, brand, model
        identity_groups = defaultdict(list)  # key: (category, brand, model), value: list of (product_id, flat_signature)

        for product_id, product_spec in products.items():
            specs = product_spec.core_specs or {}
            category = (getattr(product_spec, "category", "") or "").strip().lower()
            raw_brand = (getattr(product_spec, "brand", "") or "").strip().lower()
            brand = self.brand_mappings.get(raw_brand, raw_brand)
            model = str(getattr(product_spec, "model", "") or "").strip().lower()

            category_schema = self.core_key_specs.get(category, {})

            flat_signature = []
            for cat, fields in category_schema.items():
                cat_specs = specs.get(cat, {}) or {}
                for field in fields.keys():
                    val = cat_specs.get(field)
                    if isinstance(val, str):
                        val = val.strip().lower()
                    elif val is None:
                        val = ""
                    else:
                        val = str(val).strip().lower()
                    if val == "":
                        continue
                    flat_signature.append((cat, field, val))
            flat_signature = tuple(sorted(flat_signature))

            identity_groups[(category, brand, model)].append((product_id, flat_signature))

        # Step 2: Within each identity group, split by fuzzy flat spec similarity
        merged_groups: List[Set[str]] = []

        def specs_similar(sig1, sig2):
            # convert list of (cat, field, val) into dict {(cat, field): val}
            specs1 = { (cat, field): val for cat, field, val in sig1 }
            specs2 = { (cat, field): val for cat, field, val in sig2 }

            all_fields = set(specs1.keys()) | set(specs2.keys())
            if not all_fields:
                return True  # treat empty specs as similar
            matches = sum(
                1 for f in all_fields
                if f in specs1 and f in specs2 and approx_equal(specs1[f], specs2[f], self.similarity_threshold)
            )
            # print(matches)
            return matches / len(all_fields) >= self.similarity_threshold

        for identity, items in identity_groups.items():
            groups_in_identity: List[Set[str]] = []

            for product_id, flat_sig in items:
                placed = False
                for g in groups_in_identity:
                    # check against first product in the group
                    representative_sig = next(iter(g))[1]
                    if specs_similar(flat_sig, representative_sig):
                        g.add((product_id, flat_sig))
                        placed = True
                        break
                if not placed:
                    groups_in_identity.append({(product_id, flat_sig)})

            # keep only product IDs
            for g in groups_in_identity:
                merged_groups.append({pid for pid, _ in g})

        return merged_groups
    
    def _assign_gpids(self, product_groups: List[Set[str]]) -> Dict[str, str]:
        """Assign GPID strings to product groups"""
        gpid_mappings = {}
        
        for group_idx, product_group in enumerate(product_groups):
            gpid = f"GPID_{group_idx + 1:06d}"  # Format: GPID_000001
            
            for product_id in product_group:
                gpid_mappings[product_id] = gpid
        
        return gpid_mappings

class DataAnalyzer:
    """Analyzes the input data and generates insights"""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df
    
    def generate_data_quality_report(self) -> Dict:
        """Generate comprehensive data quality report including obvious duplicates"""
        report = {
            'total_products': len(self.df),
            'missing_values': {},
            'brand_distribution': {},
            'category_distribution': {},
            'obvious_duplicates': []
        }
        
        # 1. Missing values in key columns
        key_columns = ['product_id', 'name', 'brand', 'category', 'model', 'core_specs']
        for col in key_columns:
            missing_count = self.df[col].isna().sum() if col in self.df.columns else 0
            report['missing_values'][col] = missing_count
        
        # 2. Brand distribution
        if 'brand' in self.df.columns:
            brand_counts = self.df['brand'].dropna().str.strip().str.lower().value_counts().to_dict()
            report['brand_distribution'] = dict(sorted(brand_counts.items(), key=lambda x: -x[1]))
        
        # 3. Category distribution
        if 'category' in self.df.columns:
            category_counts = self.df['category'].dropna().str.strip().str.lower().value_counts().to_dict()
            report['category_distribution'] = dict(sorted(category_counts.items(), key=lambda x: -x[1]))
        
        # 4. Obvious duplicates
        report['obvious_duplicates'] = self.identify_obvious_duplicates()
        
        return report
    
    def identify_obvious_duplicates(self) -> List[Tuple[str, str]]:
        """
        Identify products that are exact duplicates:
        - Same brand
        - Same model
        - All key specs match (specifications)
        Returns list of (product_id1, product_id2)
        """
        potential_duplicates = []

        # Preprocess: normalize brand, model, and parse specifications
        df_clean = self.df[['product_id', 'brand', 'model', 'specifications']].dropna(subset=['brand', 'model', 'specifications']).copy()
        df_clean['brand_norm'] = df_clean['brand'].str.strip().str.lower()
        df_clean['model_norm'] = df_clean['model'].str.strip().str.lower()

        # Parse JSON strings to dict
        def parse_specs(spec):
            if isinstance(spec, dict):
                return spec
            if isinstance(spec, str):
                try:
                    return json.loads(spec)
                except json.JSONDecodeError:
                    return {}
            return {}

        df_clean['specs_dict'] = df_clean['specifications'].apply(parse_specs)

        # Flatten specifications to a hashable tuple
        def flatten_specs(specs: dict) -> tuple:
            flat = []
            for cat, sub in specs.items():
                if isinstance(sub, dict):
                    for field, val in sub.items():
                        flat.append((cat, field, str(val).strip().lower()))
            return tuple(sorted(flat))

        df_clean['flat_specs'] = df_clean['specs_dict'].apply(flatten_specs)

        # Group by brand, model, flat_specs
        group_map = {}
        for idx, row in df_clean.iterrows():
            key = (row['brand_norm'], row['model_norm'], row['flat_specs'])
            group_map.setdefault(key, []).append(row['product_id'])

        # Generate all pairs within groups with more than one product
        for product_ids in group_map.values():
            if len(product_ids) > 1:
                for pid1, pid2 in combinations(product_ids, 2):
                    potential_duplicates.append((pid1, pid2))

        return potential_duplicates



class ResultValidator:
    """Validates the quality of GPID assignments"""
    
    def __init__(self, original_df: pd.DataFrame, gpid_mappings: Dict[str, str]):
        self.df = original_df
        self.gpid_mappings = gpid_mappings
        self.core_key_specs = {
            'laptop': {
                "processor": {"brand": None, "model": None},
                "memory": {"ram_gb": None},
                "storage": {"capacity_gb": None, "type": None},
                "display": {"size_inches": None, "resolution": None, "resolution_width": None, "resolution_height": None},
                "graphics": {"type": None, "model": None},
            },
            'tv': {
                "display": {
                    "size_inches": None,
                    "resolution": None,
                    "resolution_width": None,
                    "resolution_height": None,
                    "panel_type": None,           # LED / OLED / QLED / etc.
                    "refresh_rate_hz": None,
                    "hdr_type": None              # HDR10 / Dolby Vision / etc.
                },
                "smart_features": {
                    "smart_tv": None,             # Yes/No
                    "operating_system": None      # Android TV, Tizen, WebOS...
                },
                "ports": {
                    "hdmi_ports": None,
                    "usb_ports": None
                },
                "audio": {
                    "speaker_output_watts": None,
                    "audio_technology": None      # Dolby, DTS, etc.
                }
            }
        }
    
    def validate_groupings(self) -> Dict[str, any]:
        """Validate the quality of GPID groupings including brand, model, and fuzzy key specs"""

        validation_results = {
            'total_products': len(self.gpid_mappings),
            'total_gpids': len(set(self.gpid_mappings.values())),
            'average_group_size': 0,
            'potential_issues': []
        }

        # Reverse mapping: GPID → product_ids
        gpid_groups = {}
        for pid, gpid in self.gpid_mappings.items():
            gpid_groups.setdefault(gpid, []).append(pid)

        group_sizes = [len(pids) for pids in gpid_groups.values()]
        if group_sizes:
            validation_results['average_group_size'] = sum(group_sizes) / len(group_sizes)

        # thresholds (tunable)
        large_group_threshold = 5
        singleton_threshold = 1

        def str_to_dict(val):
            """Convert JSON string to dict, leave dicts unchanged, else return {}"""
            if val is None:
                return {}
            if isinstance(val, dict):
                return val
            if isinstance(val, str):
                try:
                    return json.loads(val)
                except json.JSONDecodeError:
                    return {}
            return {}

        for gpid, product_ids in gpid_groups.items():
            size = len(product_ids)

            # Flag singletons
            if size == singleton_threshold:
                validation_results['potential_issues'].append({
                    'gpid': gpid,
                    'issue': 'singleton_group',
                    'product_ids': product_ids
                })

            # Flag overly large groups
            if size > large_group_threshold:
                validation_results['potential_issues'].append({
                    'gpid': gpid,
                    'issue': f'large_group_{size}',
                    'product_ids': product_ids
                })

            # --- Brand and model consistency using self.df ---
            subset_df = self.df[self.df['product_id'].isin(product_ids)]
            brands = set(subset_df['brand'].dropna().str.strip().str.lower())
            models = set(subset_df['model'].dropna().str.strip().str.lower())

            if len(brands) > 1:
                validation_results['potential_issues'].append({
                    'gpid': gpid,
                    'issue': 'brand_mismatch',
                    'brands': list(brands),
                    'product_ids': product_ids
                })
            if len(models) > 1:
                validation_results['potential_issues'].append({
                    'gpid': gpid,
                    'issue': 'model_mismatch',
                    'models': list(models),
                    'product_ids': product_ids
                })

            # --- Check for mismatched key specs using approx_equal ---
            all_specs = [str_to_dict(v) for v in subset_df['specifications'].dropna().tolist()]

            for category, cat_fields in self.core_key_specs.items():   # e.g. laptop/tv
                for subcat, fields in cat_fields.items():             # e.g. "processor", "memory"
                    for field in fields.keys():                       # e.g. "brand", "model"
                        values = []
                        for spec_dict in all_specs:
                            if not isinstance(spec_dict, dict):
                                continue
                            if category in spec_dict and isinstance(spec_dict[category], dict):
                                sub_dict = spec_dict[category].get(subcat, {})
                                if isinstance(sub_dict, dict):
                                    val = sub_dict.get(field)
                                    if val is not None:
                                        values.append(str(val).strip().lower())

                        # Compare all values pairwise using approx_equal
                        mismatch_found = False
                        for i in range(len(values)):
                            for j in range(i + 1, len(values)):
                                if not self.approx_equal(values[i], values[j], 0.5):
                                    mismatch_found = True
                                    break
                            if mismatch_found:
                                break

                        if mismatch_found:
                            validation_results['potential_issues'].append({
                                'gpid': gpid,
                                'issue': f'mismatched_{category}.{subcat}.{field}',
                                'values': values,
                                'product_ids': product_ids
                            })

        return validation_results




def main():
    """Main execution function"""
    parser = argparse.ArgumentParser(description='Product Matching and GPID Assignment')
    parser.add_argument('--input', required=True, help='Input CSV file path')
    parser.add_argument('--output', required=True, help='Output directory path')
    parser.add_argument('--threshold', type=float, default=0.8, help='Similarity threshold')
    parser.add_argument('--include-variants', action='store_true', help='Generate Variant IDs (bonus feature)')
    
    args = parser.parse_args()
    
    # Load data
    logger.info(f"Loading data from {args.input}")
    df = pd.read_csv(args.input)
    # df = df.tail(200)
    logger.info(f"Loaded {len(df)} products")
    
    # Analyze data
    logger.info("Performing data analysis...")
    analyzer = DataAnalyzer(df)
    data_report = analyzer.generate_data_quality_report()
    
    # Generate GPIDs
    logger.info("Generating GPIDs...")
    gpid_generator = GPIDGenerator()
    gpid_generator.similarity_threshold = args.threshold
    gpid_mappings = gpid_generator.generate_gpids(df)
    
    # BONUS: Generate Variant IDs
    variant_mappings = {}
    if hasattr(args, 'include_variants') and args.include_variants:
        logger.info("Generating Variant IDs (bonus feature)...")
        variant_mappings = gpid_generator.generate_variant_ids(df, gpid_mappings)
    
    # Validate results
    logger.info("Validating results...")
    validator = ResultValidator(df, gpid_mappings)
    validation_results = validator.validate_groupings()
    
    # Save results
    logger.info(f"Saving results to {args.output}")
    
    # Enhanced CSV with GPID column (and variant ID if generated)
    df_enhanced = df.copy()
    df_enhanced['gpid'] = df_enhanced['product_id'].map(gpid_mappings)
    if variant_mappings:
        df_enhanced['variant_id'] = df_enhanced['product_id'].map(variant_mappings)
    df_enhanced.to_csv(f"{args.output}/products_with_gpid.csv", index=False)
    
    # GPID mappings file
    gpid_df = pd.DataFrame([
        {'product_id': pid, 'gpid': gpid} 
        for pid, gpid in gpid_mappings.items()
    ])
    gpid_df.to_csv(f"{args.output}/gpid_mappings.csv", index=False)
    
    # BONUS: Variant mappings file
    if variant_mappings:
        variant_df = pd.DataFrame([
            {'product_id': pid, 'gpid': gpid_mappings[pid], 'variant_id': vid}
            for pid, vid in variant_mappings.items()
        ])
        variant_df.to_csv(f"{args.output}/variant_mappings.csv", index=False)
    
    # Reports
    with open(f"{args.output}/data_quality_report.json", 'w') as f:
        json.dump(data_report, f, indent=2, default=str)
    
    with open(f"{args.output}/validation_results.json", 'w') as f:
        json.dump(validation_results, f, indent=2, default=str)
    
    logger.info("Processing complete!")
    
    # #print summary
    unique_gpids = len(set(gpid_mappings.values()))
    unique_variants = len(set(variant_mappings.values())) if variant_mappings else 0
    
    print(f"\n=== SUMMARY ===")
    print(f"Total products processed: {len(df)}")
    print(f"Unique GPIDs generated: {unique_gpids}")
    print(f"Average products per GPID: {len(df) / unique_gpids:.2f}")
    if variant_mappings:
        print(f"Unique Variant IDs generated: {unique_variants}")
        print(f"Average variants per GPID: {unique_variants / unique_gpids:.2f}")
    print(f"Data quality issues: {len(data_report.get('potential_duplicates', []))}")

if __name__ == "__main__":
    main()


"""
USAGE EXAMPLES:

# Basic usage
python solution.py --input enriched_products_export.csv --output ./results

# With custom similarity threshold
python solution.py --input enriched_products_export.csv --output ./results --threshold 0.9

# BONUS: With Variant ID generation
python solution.py --input enriched_products_export.csv --output ./results --include-variants

# The script will generate:
# - products_with_gpid.csv (enhanced original data with GPID column)
# - gpid_mappings.csv (GPID to product mappings)
# - variant_mappings.csv (if --include-variants used)
# - data_quality_report.json (data analysis results)
# - validation_results.json (quality validation)

REQUIREMENTS:
pip install pandas numpy

TODO LIST FOR IMPLEMENTATION:
1. Complete the extract_specs_from_json() method to parse specifications and features
2. Implement the calculate_similarity() method with proper logic
3. Add robust product name normalization
4. BONUS: Enhance _create_cosmetic_signature() for variant ID generation
5. Implement comprehensive data quality analysis
6. Add validation logic for GPID quality
7. Add unit tests for core functions
8. Optimize for performance with large datasets
9. Add configuration file support
10. Implement logging throughout
11. Add error handling for edge cases

BONUS FEATURES:
- Variant ID System: Two-tier identification (GPID + Variant ID)
- Cosmetic variation detection within GPID groups
- Enhanced output with both GPID and Variant ID columns
"""
