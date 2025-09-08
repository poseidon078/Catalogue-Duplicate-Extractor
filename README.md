# Product Matching & Global ID Assignment
## Take-Home Assignment

### Background
At our e-commerce platform, we aggregate products from multiple vendors/sellers. A major challenge we face is identifying when different product listings actually represent the same physical product. This leads to:
- Duplicate search results for customers
- Difficulty in price comparison
- Poor user experience
- Inefficient inventory management

Your task is to create a system that assigns a **Global Product ID (GPID)** to group functionally identical products together, regardless of cosmetic differences.

### The Problem
You are provided with a CSV file containing product data from our PostgreSQL database. This file contains laptops and TVs from various sellers. Your challenge is to:

1. **Identify functionally identical products** across different sellers
2. **Create a Global Product ID (GPID)** system that groups products with identical core specifications
3. **Handle cosmetic variations** (color, finish, etc.) intelligently - they should share the same GPID

### Definition of "Functionally Identical Products"
Two products should have the **same GPID** if they:
- Have the same brand and model  
- Share identical core specifications (processor, storage, screen size, etc.)
- **May differ in cosmetic attributes** (color, finish, style, etc.)

**Examples:**
- ✅ "MacBook Air M2 13-inch 256GB Silver" and "MacBook Air M2 13-inch 256GB Space Gray" → **Same GPID**
- ✅ "Samsung 55" QLED 4K Smart TV" from Best Buy and Target → **Same GPID**
- ❌ "MacBook Air M2 256GB" and "MacBook Air M2 512GB" → **Different GPIDs** (different storage)
- ❌ "Samsung 55" QLED TV" and "Samsung 65" QLED TV" → **Different GPIDs** (different screen size)

### Data Description
The CSV contains enriched product data with the following key columns:
```
- id: Internal database ID
- product_id: Unique identifier from seller
- seller_id: Which vendor/seller listed this product
- category: Product category (Electronics)
- sub_category: Laptop or TV
- name: Product name/title
- description: Detailed product description
- summary: Product summary
- brand: Product brand
- model: Product model
- color: Product color
- condition: Product condition (New, Refurbished, etc.)
- series: Product series/line
- price: JSON object with pricing information
- features: JSON object with product features
- specifications: JSON object with detailed technical specs
- accessories_included: Included accessories description
- customer_reviews: JSON object with review data
- warranty: JSON object with warranty information
- category_paths: Category hierarchy array
- primary_category_path: Primary category path
```

### Core Requirements

#### GPID Algorithm Implementation
Develop an algorithm that:
1. **Extracts key specifications** from the `specifications` and `features` JSON fields
2. **Normalizes product names and specifications** (handle variations in naming)
3. **Creates similarity scoring** between products
4. **Assigns GPIDs** to group similar products
5. **Handles edge cases** (missing data, malformed specifications)
6. **Utilizes rich data** including brand, model, color, series, and detailed specs

**Key considerations:**
- Different sellers might name the same product differently
- Specifications might be in different formats/units
- Some fields might be missing or inconsistent
- Color/cosmetic variations should be grouped together
- Dataset contains approximately **6,000 products** (laptops and TVs)

#### Required Outputs
Generate the following outputs:
1. **Enhanced CSV** with new `gpid` column added
2. **GPID mapping file** showing which products were grouped together  
3. **Summary statistics** of the matching results

#### Bonus Challenge: Variant ID System ⭐⭐
For advanced candidates, implement a **two-tier identification system**:

1. **Variant ID Assignment**: Within each GPID group, assign unique **Variant IDs** based on cosmetic differences
2. **Enhanced Output**: Add `variant_id` column to the CSV
3. **Variant Mapping**: Generate a variant mapping file showing GPID → Variant relationships

**Variant ID Logic:**
- Products with **same GPID + same cosmetic attributes** → **Same Variant ID**
- Products with **same GPID + different cosmetic attributes** → **Different Variant IDs**

**Example:**
```
Product A: MacBook Air M2 256GB Silver     → GPID_001, VARIANT_001
Product B: MacBook Air M2 256GB Silver     → GPID_001, VARIANT_001 (same)
Product C: MacBook Air M2 256GB Space Gray → GPID_001, VARIANT_002 (different color)
Product D: MacBook Air M2 512GB Silver     → GPID_002, VARIANT_003 (different spec)
```

### Technical Requirements

#### Language & Libraries
- **Python** or **TypeScript/Node.js** (your choice)
- Use appropriate libraries for data processing (pandas, lodash, etc.)
- Include requirements/package files

#### Code Quality
- Clean, readable, well-documented code
- Proper error handling
- Modular design with clear separation of concerns
- Include unit tests for core functions

#### Performance
- Algorithm should handle 6,000+ products efficiently
- Consider memory usage and processing time
- Document algorithm complexity

### Deliverables

1. **Source Code** with clear structure:
   - Core GPID matching algorithm
   - Data processing and normalization logic
   - Output generation functionality
   - Basic error handling

2. **Documentation:**
   - **README.md**: How to run your solution
   - **Brief explanation** of your algorithm approach
   - **Results summary** with key findings

3. **Output Files:**
   - Enhanced CSV with GPID column
   - GPID mapping/grouping file
   - Summary statistics

### Evaluation Focus

We'll evaluate your solution based on:
- **Algorithm Effectiveness**: How well does your GPID assignment work?
- **Code Quality**: Clean, readable, maintainable code
- **Problem Understanding**: Demonstrates understanding of the product matching challenge
- **Documentation**: Clear instructions and explanation of approach

### Bonus Opportunities
- **Advanced Techniques**: ML approaches, fuzzy matching, NLP
- **Production Considerations**: Performance optimizations, error handling, scalability
- **Creative Solutions**: Novel approaches to challenging matching scenarios

### Time Expectation
**Realistic time estimates:**
- **Core Requirements**: 4-10 hours (depending on experience level)
- **With Bonus Features**: +2-6 additional hours
- **Comprehensive Solution**: 6-16 hours total

The variation depends on candidate experience, chosen bonus features, and code quality standards.

### Submission
1. Push your code to a **public GitHub repository**
2. Include clear **setup and run instructions**
3. Email the repository link with any additional notes

### Questions?
Feel free to reach out if you need clarification on any requirements. We're looking for practical problem-solving skills and clean implementation rather than academic perfection.

---

**Good luck! We're excited to see your approach to this real-world e-commerce challenge.**

---

### Sample Data Preview
```csv
id,product_id,seller_id,category,sub_category,name,brand,model,color,specifications,features
EP001,LP001,seller-123,Electronics,Laptop,"MacBook Air M2 13-inch 256GB Silver",Apple,MacBook Air M2,Silver,"{""processor"": ""Apple M2"", ""storage"": ""256GB SSD"", ""memory"": ""8GB"", ""screen_size"": ""13.6-inch""}","{""retina_display"": true, ""touch_id"": true, ""magsafe_charging"": true}"
EP002,LP002,seller-456,Electronics,Laptop,"Apple MacBook Air 13"" M2 256GB Space Gray",Apple,MacBook Air M2,Space Gray,"{""processor"": ""Apple M2"", ""storage"": ""256GB SSD"", ""memory"": ""8GB"", ""screen_size"": ""13.6-inch""}","{""retina_display"": true, ""touch_id"": true, ""magsafe_charging"": true}"
EP003,LP003,seller-789,Electronics,Laptop,"MacBook Air M2 13-inch 256GB Silver",Apple,MacBook Air M2,Silver,"{""processor"": ""Apple M2"", ""storage"": ""256GB SSD"", ""memory"": ""8GB"", ""screen_size"": ""13.6-inch""}","{""retina_display"": true, ""touch_id"": true, ""magsafe_charging"": true}"
```

**Expected GPID Assignment:**
- All three products → **Same GPID** (identical specifications, only cosmetic differences)

**Expected Variant ID Assignment (Bonus):**
- EP001 & EP003 (Silver) → **Same Variant ID** (same GPID + same color)
- EP002 (Space Gray) → **Different Variant ID** (same GPID + different color)

## 🔧 Getting Started (Optional)

We've included `SAMPLE_SOLUTION_TEMPLATE.py` as an **optional starting point**. 

**You can:**
- ✅ Use the template as-is and focus on implementing the core logic
- ✅ Adapt the structure to your preferred language (TypeScript/Node.js)  
- ✅ Create your own solution from scratch
- ✅ Mix and match - use parts of the template that help

**The template is just a suggestion - we evaluate based on results, not conformity to the template.**
