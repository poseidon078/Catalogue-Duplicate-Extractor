# Command
python /workspaces/codespaces-jupyter/notebooks/template.py --input /workspaces/codespaces-jupyter/data/enriched-products-export-2025-09-05T07-49-08.csv --output /workspaces/codespaces-jupyter/results --threshold 0.9
trying with different thresholds result in different extent of groupings

# Logic
1. _group_similar_products groups products that should share the same GPID. It first clusters products strictly by category, brand, and model, then splits each cluster into subgroups based on fuzzy similarity of core specifications. Products whose flat specs match above a configurable threshold are grouped together. The function returns a list of sets, each containing product IDs considered similar.
2. validate_groupings evaluates the quality of GPID-based product groupings. It computes summary statistics such as total products, total GPIDs, and average group size. The method identifies potential issues, including:

    - Singleton groups (groups with only one product).

    - Overly large groups (groups exceeding a configurable size threshold).

    - Mismatched core specifications within a group (e.g., differing values for the same category/subcategory/field).

    It returns a dictionary containing the summary statistics and a list of flagged issues for further inspection.
3. calculate_similarity computes a similarity score between two ProductSpecs objects. It enforces hard constraints on brand and model (must match exactly). For core specifications:

    Key specs check: Any mismatch in truly critical fields immediately sets similarity to 0.0.

    Other specs: Counts matches across overlapping categories and fields, including nested dictionaries.

    Similarity score: Returns a float between 0.0 and 1.0 representing the fraction of matching fields relative to the total number of comparable fields.
4. Parses product specifications and features JSON to extract structured core_specs and cosmetic_specs for a given category. It normalizes keys and values, maps fields to a category-specific schema, and applies heuristic NLP rules on features to fill missing core attributes like RAM, storage, display, processor (for laptops) or display size, resolution, panel type, and smart features (for TVs). Returns a tuple (core_specs, cosmetic_specs).


Key observations: The similarity threshold at 0.5 is the most practical one, as things like "13th gen" and "13th" get matched in Levenshtien fucntion
