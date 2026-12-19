 <div align="center">

<img src="assets/deal-hunter-banner.png" width="100%" alt="Deal Hunter Banner">

# DEAL HUNTER

### Multi-Marketplace Product Intelligence Platform

**An End-to-End Data Engineering Solution for E-Commerce Price Intelligence**

<br>

[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![SQL](https://img.shields.io/badge/SQL-4479A1?style=for-the-badge&logo=databricks&logoColor=white)](https://www.databricks.com/)
[![Apache Spark](https://img.shields.io/badge/Apache_Spark-E25A1C?style=for-the-badge&logo=apachespark&logoColor=white)](https://spark.apache.org/)
[![Azure](https://img.shields.io/badge/Microsoft_Azure-0078D4?style=for-the-badge&logo=microsoftazure&logoColor=white)](https://azure.microsoft.com/)
[![Databricks](https://img.shields.io/badge/Databricks-FF3621?style=for-the-badge&logo=databricks&logoColor=white)](https://www.databricks.com/)
[![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://react.dev/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/features/actions)

<br>

**4 Marketplaces** &nbsp; | &nbsp; **8 Product Categories** &nbsp; | &nbsp; **Medallion Architecture** &nbsp; | &nbsp; **Cloud Data Platform**

<h1 align="center">
  <a href="https://dealhunter-eg.vercel.app/">
    Live Demo
  </a>
</h1>

</div>

---

# Table of Contents

1. [Project Overview](#1-project-overview)
2. [Business Problem](#2-business-problem)
3. [Project Highlights](#3-project-highlights)
4. [Data Sources & Coverage](#4-data-sources--coverage)
5. [System Architecture](#5-system-architecture)
6. [Data Engineering Pipeline](#6-data-engineering-pipeline)
7. [Medallion Architecture](#7-medallion-architecture)
8. [Cross-Store Product Matching](#8-cross-store-product-matching)
9. [Silver Layer Data Model](#9-silver-layer-data-model)
10. [Gold Layer & Business Logic](#10-gold-layer--business-logic)
11. [Deal Scoring Engine](#11-deal-scoring-engine)
12. [Historical Price Intelligence](#12-historical-price-intelligence)
13. [Data Quality & Validation](#13-data-quality--validation)
14. [Data Export & Application Integration](#14-data-export--application-integration)
15. [Web Application](#15-web-application)
16. [Analytics & Business Insights](#16-analytics--business-insights)
17. [Technology Stack](#17-technology-stack)
18. [Automation & Deployment](#18-automation--deployment)
19. [Repository Structure](#19-repository-structure)
20. [Project Data Snapshot](#20-project-data-snapshot)
21. [Future Roadmap](#21-future-roadmap)
22. [Team](#22-team)

---

# 1. Project Overview

## What is Deal Hunter?

Deal Hunter is an end-to-end data engineering and product intelligence platform that collects, processes, standardizes, and analyzes e-commerce product data from multiple marketplaces in Egypt.

The project creates a centralized view of products and offers collected from different online retailers.

Instead of treating every marketplace listing as an isolated record, Deal Hunter builds a structured product identity system that enables the identification of equivalent products and variants across different stores.

The resulting data is transformed through a cloud-based Medallion Architecture using Azure Data Lake Storage Gen2 and Azure Databricks.

The curated Gold Layer provides the foundation for:

- Cross-store product and price comparison.
- Product catalog and search.
- Discount and deal evaluation.
- Historical price tracking.
- Ranked hot deals.
- Dynamic product filtering.
- Marketplace competitiveness analytics.
- Brand and category insights.

## Solution at a Glance

| Layer | Description |
|---|---|
| Data Collection | Python-based marketplace scraping |
| Data Ingestion | Structured datasets and cloud data lake ingestion |
| Data Processing | Python, Pandas, SQL, PySpark, and Databricks |
| Data Architecture | Medallion Architecture |
| Data Storage | Azure Data Lake Storage Gen2 and Delta Tables |
| Data Modeling | Product identity, variant matching, and relational constraints |
| Data Serving | Gold Delta Tables and JSON exports |
| Application | React-based product intelligence website |

---

# 2. Business Problem

E-commerce customers frequently face several challenges when comparing products across online marketplaces.

### Fragmented Product Information

The same product may appear under different names, descriptions, and specification formats across retailers.

### Inconsistent Product Specifications

Different stores use different naming conventions, units, and structures for technical attributes.

### Misleading Discount Percentages

An advertised discount does not necessarily mean that the offer is competitive compared with prices available elsewhere.

### Limited Price Visibility

Customers may find it difficult to understand how a product's price changes over time.

### Lack of Consolidated Market Insights

Marketplace pricing, availability, product distribution, and brand performance are distributed across independent sources.

## How Deal Hunter Addresses These Problems

<div align="center">

| Challenge | Deal Hunter Solution |
|:---|:---|
| Fragmented listings | Unified product identity |
| Inconsistent specifications | Category-specific standardization |
| Different product variants | Cross-store variant matching |
| Unclear price competitiveness | Market price comparison |
| Limited historical context | Daily price history |
| Scattered marketplace insights | Centralized analytics |

</div>

The central objective is to transform heterogeneous marketplace data into a consistent and useful product intelligence layer.

---

# 3. Project Highlights

<div align="center">

| <img src="https://img.shields.io/badge/01-Data%20Collection-3776AB?style=flat-square"> | **Multi-Source Data Collection** |
|---|---|
| <img src="https://img.shields.io/badge/02-Data%20Engineering-E25A1C?style=flat-square"> | **Cloud-Based Medallion Pipeline** |
| <img src="https://img.shields.io/badge/03-Data%20Modeling-0078D4?style=flat-square"> | **Cross-Store Product Matching** |
| <img src="https://img.shields.io/badge/04-Data%20Serving-FF3621?style=flat-square"> | **Business-Ready Gold Tables** |
| <img src="https://img.shields.io/badge/05-Analytics-16A34A?style=flat-square"> | **Price Intelligence & Deal Scoring** |
| <img src="https://img.shields.io/badge/06-Application-20232A?style=flat-square"> | **Interactive React Website** |

</div>

### Key Engineering Capabilities

- Category-aware data transformation.
- Brand and model normalization.
- Product variant identification.
- Unique cross-store matching identifiers.
- Primary Key and Foreign Key constraints.
- Incremental historical price storage using `MERGE INTO`.
- Window-function-based ranking.
- Precomputed search and filtering datasets.
- Deal scoring and marketplace competitiveness calculations.
- Automated JSON generation from Databricks SQL Warehouse.

---

# 4. Data Sources & Coverage

Deal Hunter currently integrates four e-commerce marketplaces.

<div align="center">

| Marketplace | Data Source |
|:---:|:---|
| **Amazon Egypt** | Amazon.eg |
| **Noon** | Noon.com |
| **Dream 2000** | Dream2000.com |
| **Dubai Phone** | DubaiPhone.com |

</div>

## Supported Product Categories

The data pipeline processes eight major product categories.

| Category | Standardized Specifications |
|---|---|
| Mobile Phones | RAM, Storage, Color, Screen Size, Network, Refresh Rate, OS, Battery |
| Tablets | RAM, Storage, Color, Screen Size, Network, OS, Battery |
| Laptops | CPU, GPU, RAM, Storage, Screen Size, Color, OS |
| Desktops | CPU, GPU, RAM, Storage, Screen Size, Color, OS |
| Monitors | Screen Size, Resolution, Refresh Rate, Color |
| TVs | Screen Size, Resolution, Refresh Rate, Color, OS |
| Wearables | Screen Size, Color, Storage, Battery |
| Smart Pens & Styli | Color and standardized product identity |

## Collected Data Attributes

The source datasets contain marketplace-specific information, including:

**Product Identification**
- Product name.
- Brand and model.
- Product category and subcategory.
- Parent product identifier.
- Marketplace-specific item identifier.
- Product URL and image URL.

**Pricing Information**
- Original price.
- Price after discount.
- Advertised discount percentage.
- Savings amount.

**Marketplace Information**
- Store.
- Seller.
- Availability.
- Scraping date and time.

**Customer Information**
- Rating.
- Number of ratings.
- Available verification indicators.

**Technical Specifications**
- Product-specific JSON details.
- RAM and storage.
- CPU and GPU.
- Display specifications.
- Battery and connectivity information.
- Operating system and other category attributes.

The exact attributes depend on the product category and the marketplace from which the data was collected.

---

# 5. System Architecture

## 5.1 High-Level Architecture

The platform consists of interconnected data collection, cloud processing, storage, and application components.

<div align="center">

<img src="assets/deal-hunter-workflow.jpeg" width="100%" alt="Deal Hunter Data Engineering Workflow">

**Figure 1 — End-to-End Deal Hunter Workflow**

</div>

## 5.2 Logical System Architecture

```mermaid
flowchart TB

    subgraph SOURCE["01 — SOURCE SYSTEMS"]
        AMZ["Amazon Egypt"]
        NOON["Noon"]
        DREAM["Dream 2000"]
        DUBAI["Dubai Phone"]
    end

    subgraph EXTRACT["02 — EXTRACTION"]
        SCRAPER["Python Scrapers"]
        BS["BeautifulSoup"]
        SEL["Selenium"]
        ENRICH["Product Data & Specification Enrichment"]
    end

    subgraph INGEST["03 — INGESTION"]
        FILES["Structured CSV Datasets"]
        ADLS[("Azure Data Lake Storage Gen2")]
    end

    subgraph PROCESS["04 — PROCESSING"]
        DBX["Azure Databricks"]
        JOBS["Databricks Jobs"]
        BRONZE[("BRONZE")]
        SILVER[("SILVER")]
        GOLD[("GOLD")]
    end

    subgraph SERVE["05 — SERVING"]
        EXPORT["Python Gold Export"]
        JSON[("Static JSON Datasets")]
    end

    subgraph APP["06 — APPLICATION"]
        REACT["React Website"]
        SEARCH["Search & Product Catalog"]
        COMPARE["Price Comparison"]
        DEALS["Deal Analysis"]
        ANALYTICS["Analytics Dashboard"]
    end

    AMZ --> SCRAPER
    NOON --> SCRAPER
    DREAM --> SCRAPER
    DUBAI --> SCRAPER

    SCRAPER --> BS
    SCRAPER --> SEL
    BS --> ENRICH
    SEL --> ENRICH

    ENRICH --> FILES
    FILES --> ADLS
    ADLS --> BRONZE

    BRONZE --> DBX
    DBX --> JOBS
    JOBS --> SILVER
    SILVER --> GOLD

    GOLD --> EXPORT
    EXPORT --> JSON
    JSON --> REACT

    REACT --> SEARCH
    REACT --> COMPARE
    REACT --> DEALS
    REACT --> ANALYTICS

    classDef source fill:#172554,stroke:#60A5FA,color:#fff
    classDef extract fill:#164E63,stroke:#22D3EE,color:#fff
    classDef ingest fill:#312E81,stroke:#818CF8,color:#fff
    classDef bronze fill:#78350F,stroke:#F59E0B,color:#fff
    classDef silver fill:#374151,stroke:#CBD5E1,color:#fff
    classDef gold fill:#713F12,stroke:#FDE68A,color:#fff
    classDef app fill:#14532D,stroke:#4ADE80,color:#fff

    class AMZ,NOON,DREAM,DUBAI source
    class SCRAPER,BS,SEL,ENRICH extract
    class FILES,ADLS,DBX,JOBS ingest
    class BRONZE bronze
    class SILVER silver
    class GOLD gold
    class EXPORT,JSON,REACT,SEARCH,COMPARE,DEALS,ANALYTICS app
```

## 5.3 Component Responsibilities

| Component | Responsibility |
|---|---|
| Python Scrapers | Collect product and marketplace information |
| BeautifulSoup | Parse HTML content |
| Selenium | Automate browser-based extraction |
| Azure Data Lake Storage Gen2 | Centralized cloud data storage |
| Azure Databricks | Distributed data processing environment |
| PySpark | Data transformation and processing |
| Delta Tables | Structured storage for Silver and Gold data |
| Databricks Jobs | Processing workflow automation |
| GitHub Actions | Website build, scheduled data export, and deployment |
| Python Export Script | Extract Gold data through Databricks SQL Warehouse and generate JSON |
| React | Application interface and user interaction |

**Architecture clarification:** The current application consumes exported JSON datasets. Flask REST API integration is a future enhancement, not part of the current serving path.

---

# 6. Data Engineering Pipeline

The data engineering workflow is organized into distinct stages, each responsible for a specific part of the data lifecycle.

## Stage 01 — Data Extraction

Python scrapers collect product information from the supported marketplaces.

The extraction layer combines HTML parsing and browser automation to handle different marketplace structures.

**Technologies:**
- Python
- BeautifulSoup
- Selenium
- Pandas

The output consists of structured marketplace datasets containing product identifiers, pricing information, availability, and available specifications.

## Stage 02 — Specification Enrichment

Product details are not always available in a single consistent field.

The transformation workflow handles specification information stored in different structures.

For Amazon, specification dictionaries are extracted from:

- `item_details`
- `additional_details`
- `other_specs`

For Noon, Dubai Phone, and Dream 2000, the transformation workflow processes the `specifications` JSON column.

The extracted information is then mapped to standardized category-specific fields.

## Stage 03 — Cloud Data Ingestion

Structured datasets are uploaded to Azure Data Lake Storage Gen2.

The data lake provides centralized cloud storage and separates incoming source data from downstream transformation processes.

## Stage 04 — Distributed Processing

Azure Databricks provides the cloud processing environment.

The processing workflow uses PySpark and Databricks SQL to:

- Clean and standardize incoming datasets.
- Normalize product identities.
- Extract category-specific specifications.
- Generate cross-store matching identifiers.
- Create structured Silver tables.
- Build application-ready Gold tables.

## Stage 05 — Data Serving

Gold Layer tables are queried through the Databricks SQL Warehouse.

The Python export process retrieves the curated datasets and converts them into optimized JSON files.

These files are consumed by the React website.

---

# 7. Medallion Architecture

Deal Hunter uses a three-layer Medallion Architecture to organize the data lifecycle.

<div align="center">

<img src="https://img.shields.io/badge/BRONZE-Raw%20Data-B45309?style=for-the-badge" alt="Bronze">
<img src="https://img.shields.io/badge/SILVER-Cleaned%20Data-64748B?style=for-the-badge" alt="Silver">
<img src="https://img.shields.io/badge/GOLD-Curated%20Data-CA8A04?style=for-the-badge" alt="Gold">

</div>

```mermaid
flowchart TD

    A["Marketplace Datasets"]

    subgraph B["BRONZE LAYER"]
        B1["Raw CSV Files"]
        B2["Source-Based Organization"]
        B3["Landing Volume"]
        B1 --> B2 --> B3
    end

    subgraph S["SILVER LAYER"]
        S1["JSON Specification Parsing"]
        S2["Brand & Model Standardization"]
        S3["Category Attribute Extraction"]
        S4["Variant Identification"]
        S5["Cross-Store Matching IDs"]
        S6["Typed Delta Tables"]
        S1 --> S2 --> S3 --> S4 --> S5 --> S6
    end

    subgraph G["GOLD LAYER"]
        G1["Unified Offers"]
        G2["Product Catalog"]
        G3["Price Comparisons"]
        G4["Hot Deals"]
        G5["Historical Price Intelligence"]
        G6["Analytics & Quality Metrics"]
    end

    O["JSON Export"]
    W["React Website"]

    A --> B1
    B3 --> S1
    S6 --> G1
    G1 --> G2
    G1 --> G3
    G1 --> G4
    G1 --> G5
    G1 --> G6

    G2 --> O
    G3 --> O
    G4 --> O
    G5 --> O
    G6 --> O
    O --> W

    style B fill:#78350F,stroke:#F59E0B,color:#fff
    style S fill:#374151,stroke:#CBD5E1,color:#fff
    style G fill:#713F12,stroke:#FDE68A,color:#fff
```

## 7.1 Bronze Layer — Raw Data

**Catalog:** `dealhunter`  
**Schema / Storage Organization:** Bronze

The Bronze Layer represents the initial data storage stage.

Responsibilities:

- Receive datasets from the collection process.
- Preserve source-level product information.
- Maintain marketplace-specific organization.
- Provide input files for downstream processing.

The Databricks processing workflow reads the source datasets through Unity Catalog Volumes.

## 7.2 Silver Layer — Standardized Data

**Catalog:** `dealhunter`  
**Schema:** `silver`

The Silver Layer is responsible for converting marketplace-specific records into a unified product and offer structure.

### Main Transformation Operations

| Transformation | Purpose |
|---|---|
| JSON Parsing | Extract nested product specifications |
| Brand Normalization | Standardize different brand representations |
| Model Extraction | Generate consistent product model identities |
| Category Mapping | Organize products by supported category |
| Specification Extraction | Convert unstructured attributes into structured fields |
| Unit Normalization | Standardize values such as storage and screen size |
| Variant Matching | Identify equivalent product variants across stores |
| ID Generation | Create consistent product and offer identifiers |
| Data Validation | Verify uniqueness and prevent invalid identifier values |

### Examples of Data Quality Corrections

The transformation notebook implements specific corrections for real marketplace data inconsistencies.

**RAM and Storage Validation**
- Prevent RAM values from being incorrectly interpreted as storage capacity.
- Normalize fractional storage representations, such as `15.99 GB` to `16 GB`.

**Screen Size Normalization**
- Convert incorrectly represented centimeter measurements into inches where applicable.
- Handle values labeled as centimeters that actually represent inches.
- Remove resolution strings before parsing screen sizes.
- Support Arabic inch notation.

**Model Identity Cleaning**
- Normalize brand aliases.
- Remove irrelevant title suffixes.
- Handle product bundle and accessory text.
- Prevent invalid UUID values from being treated as model numbers.
- Preserve meaningful model distinctions such as 4G and 5G.

**Variant Matching Improvements**
- Apply category-specific variant keys.
- Avoid unnecessary RAM matching for Apple iPhones and iPads.
- Include discrete GPU information when relevant for laptops and desktops.
- Handle wearable-specific model and color differences.

These rules improve the consistency of product matching across heterogeneous marketplace datasets.

## 7.3 Gold Layer — Business-Ready Data

**Catalog:** `dealhunter`  
**Schema:** `gold`

The Gold Layer converts standardized Silver data into business-ready datasets.

It provides the structures required by the website and analytics features.

Main outputs include:

- Unified marketplace offers.
- Product catalog cards.
- Cross-store price comparison matches.
- Ranked hot deals.
- Historical price records.
- Detected price drops.
- Precomputed filtering facets.
- Store competitiveness metrics.
- Brand and category summaries.
- Pipeline data quality metrics.

---

# 8. Cross-Store Product Matching

## The Core Data Engineering Challenge

One of the most important parts of Deal Hunter is identifying when different marketplaces are selling the same product or product variant.

A single device can appear with:

- Different product titles.
- Different brand naming conventions.
- Different specification formats.
- Different variant descriptions.
- Different marketplace-specific identifiers.

Matching products using only their titles or store identifiers would not provide reliable cross-marketplace comparison.

To address this, Deal Hunter implements a multi-level product identity system.

## 8.1 Four-Level Identifier Architecture

| Identifier | Composition | Purpose |
|---|---|---|
| `id_part_1` | `brand + normalized model` | Identifies the base product model |
| `id_part_2` | Category-specific variant attributes | Identifies the specific variant |
| `match_id` | `id_part_1 + id_part_2` | Enables cross-store variant matching |
| `full_id` | `match_id + store_item_id` | Unique marketplace offer identifier |

### Identifier Relationship

```mermaid
flowchart TD

    A["Normalized Brand + Model"]
    B["id_part_1"]

    C["Variant Specifications"]
    D["id_part_2"]

    E["Cross-Store Matching Key"]
    F["match_id"]

    G["Marketplace Item Identifier"]
    H["full_id"]

    A --> B
    C --> D
    B --> E
    D --> E
    E --> F
    G --> H
    F --> H

    style B fill:#1D4ED8,stroke:#93C5FD,color:#fff
    style D fill:#0F766E,stroke:#5EEAD4,color:#fff
    style F fill:#713F12,stroke:#FDE68A,color:#fff
    style H fill:#14532D,stroke:#4ADE80,color:#fff
```

## 8.2 Identifier Example

Consider a Samsung Galaxy S25 Ultra with different RAM, storage, and color variants.

| Attribute | Example |
|---|---|
| Brand | Samsung |
| Model | Galaxy S25 Ultra |
| RAM | 12 GB |
| Storage | 256 GB |
| Color | Titanium Black |

The normalized identifiers could be represented as:

```text
id_part_1:
samsung_galaxy_s25_ultra

id_part_2:
12gb_256gb_titanium_black

match_id:
samsung_galaxy_s25_ultra__12gb_256gb_titanium_black

full_id:
samsung_galaxy_s25_ultra__12gb_256gb_titanium_black__B0DSLS4MN7
```

The same variant can have a different `full_id` for each marketplace while retaining the same `match_id`.

This allows the pipeline to compare equivalent offers without confusing different configurations.

## 8.3 Marketplace Identifier Mapping

| Marketplace | Parent Identifier | Item Identifier |
|---|---|---|
| Amazon | `parent_asin` | `asin` |
| Noon | `parent_sku` | `sku` |
| Dubai Phone | `parent_sku` | `sku` |
| Dream 2000 | `parent_sku` | `variant_id` |

Dream 2000 uses `variant_id` as its item-level identifier because the source SKU field contains nulls and duplicate values.

## 8.4 Cross-Store Matching Logic

The matching process follows these steps:

1. Normalize brand and model identity.
2. Extract category-specific variant attributes.
3. Construct `id_part_1`.
4. Construct `id_part_2`.
5. Combine both identifiers into `match_id`.
6. Append the marketplace item identifier to generate `full_id`.
7. Group equivalent offers using `match_id`.
8. Compare offers only when the required matching conditions are satisfied.

**Result:** The system can distinguish between different variants of the same model while enabling comparisons of equivalent products across marketplaces.

---

# 9. Silver Layer Data Model

The Silver database uses a master product table connected to eight category-specific offer tables.

## 9.1 Relational Structure

```mermaid
erDiagram

    PRODUCTS ||--o{ MOBILE_PHONES : contains
    PRODUCTS ||--o{ TABLETS : contains
    PRODUCTS ||--o{ LAPTOPS : contains
    PRODUCTS ||--o{ DESKTOPS : contains
    PRODUCTS ||--o{ MONITORS : contains
    PRODUCTS ||--o{ TVS : contains
    PRODUCTS ||--o{ WEARABLES : contains
    PRODUCTS ||--o{ STYLI : contains

    PRODUCTS {
        string id_part_1 PK
        string model_name
        string brand_name
        string category
        string subcategory
    }

    MOBILE_PHONES {
        string full_id PK
        string id_part_1 FK
        string match_id
        string store
        double price_after_discount
        string ram_std
        string storage_std
        string battery_std
    }

    TABLETS {
        string full_id PK
        string id_part_1 FK
        string match_id
        string store
        double price_after_discount
        string ram_std
        string storage_std
    }

    LAPTOPS {
        string full_id PK
        string id_part_1 FK
        string match_id
        string store
        double price_after_discount
        string cpu_std
        string gpu_std
        string ram_std
        string storage_std
    }

    DESKTOPS {
        string full_id PK
        string id_part_1 FK
        string match_id
        string store
        double price_after_discount
        string cpu_std
        string gpu_std
    }

    MONITORS {
        string full_id PK
        string id_part_1 FK
        string match_id
        string store
        double price_after_discount
        string resolution_std
        string refresh_rate_std
    }

    TVS {
        string full_id PK
        string id_part_1 FK
        string match_id
        string store
        double price_after_discount
        string resolution_std
        string refresh_rate_std
    }

    WEARABLES {
        string full_id PK
        string id_part_1 FK
        string match_id
        string store
        double price_after_discount
        string battery_std
    }

    STYLI {
        string full_id PK
        string id_part_1 FK
        string match_id
        string store
        double price_after_discount
        string color_std
    }
```

## 9.2 Silver Tables

The Silver schema contains nine managed Delta tables.

| Table | Description |
|---|---|
| `products` | Master product catalog |
| `mobile_phones` | Standardized mobile phone offers |
| `tablets` | Standardized tablet offers |
| `laptops` | Standardized laptop offers |
| `desktops` | Standardized desktop offers |
| `monitors` | Standardized monitor offers |
| `tvs` | Standardized TV offers |
| `wearables` | Standardized wearable offers |
| `styli` | Standardized smart pen and stylus offers |

## 9.3 Database Integrity

The database enforces a relational structure through Unity Catalog constraints.

**Primary Keys**
- `products.id_part_1`
- `full_id` in each category table.

**Foreign Keys**
- Each category table references `products.id_part_1`.

This design separates base product identity from individual marketplace offers.

It also enables consistent product-level organization while preserving store-specific information.

---

# 10. Gold Layer & Business Logic

The Gold Layer is the main business-serving layer of Deal Hunter.

It consolidates the eight Silver offer tables and produces unified datasets for the website and analytical operations.

## 10.1 Gold Data Model

```mermaid
flowchart TB

    subgraph SILVER["SILVER SCHEMA"]
        P["products"]
        M["mobile_phones"]
        T["tablets"]
        L["laptops"]
        D["desktops"]
        MO["monitors"]
        TV["tvs"]
        W["wearables"]
        ST["styli"]
    end

    subgraph GOLD["GOLD SCHEMA"]
        U["all_offers_unified"]
        C["product_catalog_cards"]
        PM["price_comparison_matches"]
        HD["hot_deals"]
        PH["price_history"]
        PD["price_drops"]
        FF["filter_facets"]
        SC["store_competitiveness"]
        BS["category_brand_summary"]
        DQ["pipeline_data_quality"]
    end

    P --> C
    M --> U
    T --> U
    L --> U
    D --> U
    MO --> U
    TV --> U
    W --> U
    ST --> U

    U --> C
    U --> PM
    U --> HD
    U --> PH
    PH --> PD
    U --> FF
    U --> SC
    U --> BS
    U --> DQ

    style SILVER fill:#374151,stroke:#CBD5E1,color:#fff
    style GOLD fill:#713F12,stroke:#FDE68A,color:#fff
```

## 10.2 Gold Tables

The Gold schema contains ten business-oriented Delta tables.

| Gold Table | Purpose |
|---|---|
| `all_offers_unified` | Consolidates all category offers into one standardized structure |
| `product_catalog_cards` | Creates one product card per base product |
| `price_comparison_matches` | Groups equivalent variants available across multiple stores |
| `hot_deals` | Calculates and ranks competitive offers |
| `price_history` | Stores historical daily price records |
| `price_drops` | Identifies products with recorded price reductions |
| `filter_facets` | Precomputes filtering values and product counts |
| `store_competitiveness` | Measures marketplace pricing and availability performance |
| `category_brand_summary` | Summarizes brand and category performance |
| `pipeline_data_quality` | Tracks data quality metrics by run date, store, and category |

## 10.3 Unified Offers Table

`dealhunter.gold.all_offers_unified` is the central Gold dataset.

It combines all eight Silver category tables using `UNION ALL`.

Its responsibilities include:

- Unifying common product and offer attributes.
- Preserving category-specific specifications.
- Calculating effective pricing information.
- Normalizing stock availability.
- Building specification JSON objects.
- Attaching cross-store matching statistics.
- Ranking offers within matched product groups.

### Unified Offer Information

| Attribute Group | Example Fields |
|---|---|
| Identity | `full_id`, `match_id`, `id_part_1` |
| Marketplace | `store`, `seller`, `store_item_id` |
| Product | `category`, `brand_std`, `model_name_std` |
| Pricing | `original_price`, `effective_price` |
| Discounts | `computed_discount_pct`, `computed_savings` |
| Availability | `availability`, `is_in_stock` |
| Reviews | `rate_numeric`, `number_of_rates` |
| Specifications | `specs_json` |
| Matching | `match_store_count`, `price_rank_in_match` |

## 10.4 Product Catalog Cards

`product_catalog_cards` creates one consolidated record for each base product using `id_part_1`.

It aggregates:

- Minimum and maximum effective prices.
- Best available discount.
- Maximum savings.
- Number of offers.
- Number of in-stock offers.
- Number of available marketplaces.
- Available stores.
- Average rating.
- Total review count.
- Latest scraping date.
- Cheapest store.
- Best offer link.
- Representative product image.

The best offer is selected using availability, price, rating, and deterministic identifier ordering.

This structure powers the main catalog and global search experience.

## 10.5 Cross-Store Price Comparison

`price_comparison_matches` groups offers using `match_id`.

Only matching groups with at least two distinct stores are included.

For each matched variant, the table calculates:

- Number of participating stores.
- Number of available offers.
- Lowest price.
- Highest price.
- Average price.
- Price spread.
- Price spread percentage.
- Cheapest marketplace.
- Sorted offer details.

The resulting offers are stored in `offers_json` for efficient application consumption.

---

# 11. Deal Scoring Engine

One of the most important analytical components is the Hot Deals scoring process.

Rather than ranking offers only by their advertised discount percentage, Deal Hunter combines several indicators to evaluate the competitiveness of each offer.

## 11.1 Scoring Factors

| Factor | Description |
|---|---|
| Retailer Discount | Advertised discount calculated from original and effective prices |
| Below-Market Price | Difference between the offer price and the average matched market price |
| Rating Trust | Customer rating and review count |
| Verification | Availability of a verified seller or offer badge |
| Historical Price | Whether the offer is at or below its recorded historical minimum |

## 11.2 Deal Score Formula

The current Gold SQL implementation uses the following scoring logic:

\[
\begin{aligned}
DealScore ={}&
0.8 \times \min(DiscountPct,50)\\
&+1.2 \times \min(BelowMarketPct,40)\\
&+RatingBonus\\
&+HistoricalBonus
\end{aligned}
\]

Where:

**Rating Bonus**

| Condition | Bonus |
|---|---:|
| Rating ≥ 4.0 and at least 5 reviews | +10 |
| Rating ≥ 3.5 | +5 |
| Verified badge | +4 |
| Otherwise | 0 |

**Historical Bonus**

| Condition | Bonus |
|---|---:|
| At least two history days and current price is at or below recorded all-time low | +8 |
| Otherwise | 0 |

The score is rounded to two decimal places.

The implementation also applies the following rules:

- Only in-stock offers are considered.
- Effective price must be greater than zero.
- An offer must have a meaningful discount or be priced below its matched market average.
- Duplicate offers belonging to the same matching group are reduced to the highest-scoring offer.

## 11.3 Deal Ranking

The final Gold table provides:

- `deal_score`
- `global_rank`
- `category_rank`
- `below_market_pct`
- `is_all_time_low`

The result powers the global and category-specific Hot Deals sections.

**Important:** The scoring engine ranks competitive offers; it is not a machine-learning prediction model.

---

# 12. Historical Price Intelligence

Deal Hunter maintains historical price information instead of relying exclusively on the latest scraped price.

## 12.1 Price History

The `price_history` table stores records using:

- `full_id`
- `match_id`
- `id_part_1`
- `category_slug`
- `store`
- `scrape_date`
- `original_price`
- `effective_price`
- `discount_percent`
- `is_in_stock`

The table is maintained through `MERGE INTO`.

The merge key is:

```sql
ON tgt.full_id = src.full_id
AND tgt.scrape_date = src.scrape_date
```

This allows records from repeated daily runs to be updated for the same product and date, while new dates are inserted as additional history.

## 12.2 Price Drop Detection

The `price_drops` table uses window functions to compare historical prices.

Main operations:

- `LAG()` to retrieve the previous recorded price.
- `MIN()` to calculate the lowest recorded price.
- `COUNT()` to calculate available history points.
- `ROW_NUMBER()` to identify the latest record.

### Price Drop Calculation

\[
DropAmount = PreviousPrice - CurrentPrice
\]

\[
DropPercent =
\frac{PreviousPrice-CurrentPrice}{PreviousPrice}
\times 100
\]

A record is included when:

- A previous price exists.
- The current price is lower than the previous recorded price.
- The product is currently in stock.

The table also provides an `is_all_time_low` indicator.

## 12.3 Price Intelligence Flow

```mermaid
flowchart TD

    A["Daily Product Offers"]
    B["Gold: all_offers_unified"]
    C["Gold: price_history"]
    D["MERGE INTO"]
    E["Historical Price Records"]
    F["LAG & Window Functions"]
    G["Gold: price_drops"]
    H["Price History & Price Drop Views"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H

    style C fill:#1D4ED8,stroke:#93C5FD,color:#fff
    style G fill:#713F12,stroke:#FDE68A,color:#fff
```

---

# 13. Data Quality & Validation

Data quality is addressed during transformation, database creation, and Gold processing.

## 13.1 Transformation Assertions

The transformation notebook runs automated assertions to verify:

- Global uniqueness of `full_id`.
- Absence of literal `nan` tokens in generated identifiers.
- Prevention of UUID values leaking into normalized model identity.
- Prevention of invalid RAM values being interpreted as laptop or desktop storage.

The notebook output reports:

**ALL QUALITY ASSERTIONS PASSED**

For the 9,393-row transformation snapshot, all generated `full_id` values were unique.

## 13.2 Database Integrity

Silver tables enforce:

- Non-null primary identifiers.
- Primary Key constraints on `full_id`.
- Foreign Key constraints linking offers to the master product table.

## 13.3 Pipeline Data Quality Table

The Gold table `pipeline_data_quality` tracks metrics by run date, marketplace, and category.

| Metric | Description |
|---|---|
| `row_count` | Total offers |
| `distinct_products` | Number of distinct base products |
| `null_price_count` | Offers with missing effective prices |
| `null_image_count` | Offers with missing product images |
| `out_of_stock_count` | Offers that are not in stock |
| `matched_offers_count` | Offers participating in cross-store matches |

This provides a structured way to monitor the quality and completeness of marketplace datasets.

---

# 14. Data Export & Application Integration

The Gold Layer is consumed by the website through a dedicated Python export script:

`gold_layer/export_gold_to_json.py`

The script connects to the Databricks SQL Warehouse using the Databricks SQL Statements API.

## 14.1 Export Process

```mermaid
sequenceDiagram

    participant G as GitHub Actions
    participant P as Python Export Script
    participant D as Databricks SQL Warehouse
    participant T as Gold Delta Tables
    participant J as JSON Datasets
    participant W as React Website

    G->>P: Scheduled or manual execution
    P->>D: Submit SQL statement
    D->>T: Query Gold tables
    T-->>D: Return query results
    D-->>P: JSON_ARRAY results
    P->>D: Poll statement status
    D-->>P: Statement completed
    P->>P: Convert typed values
    P->>J: Write optimized JSON files
    G->>W: Build and deploy website
    W->>J: Load application datasets
```

## 14.2 Exported Dataset Structure

The export script generates organized JSON datasets under:

`website/public/data/`

| Output | Purpose |
|---|---|
| `catalog/{category}.json` | Product catalog records by category |
| `offers/{category}.json` | Marketplace offers by category |
| `matches/{category}.json` | Cross-store comparison records |
| `search_index.json` | Lightweight global product search index |
| `hot_deals.json` | Ranked hot deals |
| `price_drops.json` | Recent price drop records |
| `facets.json` | Precomputed category filtering values |
| `analytics.json` | Marketplace and brand analytics |
| `history/price_history.json` | Historical product price series |
| `meta.json` | Export metadata and dataset counts |

## 14.3 Export Optimizations

The Python export process includes:

- Databricks SQL Warehouse statement execution.
- Statement status polling.
- Result chunk retrieval.
- Data type conversion.
- JSON parsing for specification and offer fields.
- Category-based dataset splitting.
- Compact JSON serialization.
- Lightweight global search index generation.
- Dataset metadata generation.

The export process writes compact JSON files to reduce the size of the static website data.

---

# 15. Web Application

The React application is the user-facing layer of Deal Hunter.

It consumes the exported JSON datasets and provides an interface for product discovery, comparison, deal exploration, and analytics.

## 15.1 Application Pages

| Page | Route | Purpose |
|---|---|---|
| Homepage | `/` | Main product discovery experience |
| Hot Deals | `/deals` | Ranked competitive offers |
| Search | `/search` | Search across the product catalog |
| Category | `/category/:slug` | Category-specific catalog |
| Product Details | `/product/:categorySlug/:idPart1` | Product information and offers |
| Analytics | `/analytics` | Marketplace and brand insights |
| About | `/about` | Project information |

## 15.2 Main Application Features

### Product Discovery

- Browse supported product categories.
- Search across the unified product catalog.
- View product cards with pricing and marketplace information.
- Navigate to detailed product pages.

### Product Comparison

- Compare equivalent product variants across marketplaces.
- View available offers and prices.
- Identify the cheapest available offer.
- Review marketplace availability and ratings.

### Deal Evaluation

- Explore ranked hot deals.
- Evaluate promotional prices using cross-store price benchmarks.
- Review below-market price indicators.
- Explore offers with historical low-price indicators.

### Product Filtering

The filtering system uses precomputed Gold facets.

Available dimensions include:

- Brand.
- Store.
- Subcategory.
- RAM.
- Storage.
- Screen size.
- Resolution.
- Refresh rate.
- CPU.
- GPU.
- Network.
- Operating system.
- Base color.

### Historical Price Views

- Explore recorded price history.
- Review historical price drops.
- Identify products with recorded all-time-low indicators.

### Analytics

- Store competitiveness.
- Price win rate.
- Product availability.
- Average discount.
- Brand and category summaries.

## 15.3 Application Screenshots

### Homepage

<div align="center">
<img src="assets/screenshots/homepage.png" width="100%" alt="Deal Hunter Homepage">
</div>

### Product Comparison

<div align="center">
<img src="assets/screenshots/product-comparison.png" width="100%" alt="Deal Hunter Product Comparison">
</div>

### Fake Deals Analysis

<div align="center">
<img src="assets/screenshots/fake-deals.png" width="100%" alt="Deal Hunter Fake Deals Analysis">
</div>

### Analytics Dashboard

<div align="center">
<img src="assets/screenshots/analytics-dashboard.png" width="100%" alt="Deal Hunter Analytics Dashboard">
</div>

---

# 16. Analytics & Business Insights

The Gold Layer provides precomputed analytical datasets for marketplace and product intelligence.

## 16.1 Store Competitiveness

`dealhunter.gold.store_competitiveness`

Measures marketplace performance by store and category.

Key metrics:

- Total offers.
- In-stock offers.
- In-stock rate.
- Average effective price.
- Average discount.
- Average rating.
- Matched offers.
- Price wins.
- Price win rate.

### Price Win Rate

\[
PriceWinRate =
\frac{PriceWins}{MatchedOffers}
\times 100
\]

The price win is determined by the ranking of offers within a matched product variant.

## 16.2 Category & Brand Summary

`dealhunter.gold.category_brand_summary`

Provides brand-level analysis for each category.

| Metric | Description |
|---|---|
| Distinct Models | Number of distinct base products |
| Total Offers | Number of marketplace offers |
| Store Count | Number of participating marketplaces |
| Minimum Price | Lowest effective price |
| Median Price | Median effective price |
| Maximum Price | Highest effective price |
| Average Discount | Average computed discount percentage |

## 16.3 Filter Facets

`dealhunter.gold.filter_facets`

Precomputes filter values for the application.

Each facet record includes:

- Category.
- Facet name.
- Facet value.
- Offer count.
- Product count.

This reduces the need for the frontend to repeatedly calculate filter distributions from raw offer records.

---

# 17. Technology Stack

<div align="center">

### Programming Languages

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-4479A1?style=for-the-badge&logo=databricks&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)

### Data Collection & Processing

![BeautifulSoup](https://img.shields.io/badge/BeautifulSoup-3776AB?style=flat-square)
![Selenium](https://img.shields.io/badge/Selenium-43B02A?style=flat-square&logo=selenium&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![Apache Spark](https://img.shields.io/badge/Apache_Spark-E25A1C?style=flat-square&logo=apachespark&logoColor=white)
![PySpark](https://img.shields.io/badge/PySpark-E25A1C?style=flat-square&logo=apachespark&logoColor=white)

### Cloud & Data Platform

![Microsoft Azure](https://img.shields.io/badge/Microsoft_Azure-0078D4?style=flat-square&logo=microsoftazure&logoColor=white)
![Azure Data Lake](https://img.shields.io/badge/ADLS_Gen2-0078D4?style=flat-square&logo=microsoftazure&logoColor=white)
![Databricks](https://img.shields.io/badge/Databricks-FF3621?style=flat-square&logo=databricks&logoColor=white)
![Delta Lake](https://img.shields.io/badge/Delta_Lake-003366?style=flat-square)

### Automation & Deployment

![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white)
![GitHub Pages](https://img.shields.io/badge/GitHub_Pages-222222?style=flat-square&logo=githubpages&logoColor=white)

### Frontend & Visualization

![React](https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![Recharts](https://img.shields.io/badge/Recharts-22B5BF?style=flat-square)

</div>

---

# 18. Automation & Deployment

The project separates data processing automation from website deployment.

## GitHub Actions — Website Workflow

The workflow is maintained in:

`.github/workflows/deploy-website.yml`

It supports:

- Push-triggered website builds.
- Daily scheduled execution.
- Manual workflow dispatch.
- Optional Gold JSON refresh from Databricks.
- React production build.
- GitHub Pages deployment.

## Scheduled Data Export

The scheduled workflow runs at `04:00 UTC`.

When the required Databricks secrets are configured, it executes the Gold export script before building the website.

Required repository secrets:

| Secret | Purpose |
|---|---|
| `DATABRICKS_HOST` | Databricks workspace URL |
| `DATABRICKS_TOKEN` | Authentication token |
| `DATABRICKS_WAREHOUSE_ID` | SQL Warehouse identifier |

If the Databricks secrets are not configured, the workflow uses the committed JSON data already available in the website directory.

## Databricks Jobs

Databricks Jobs are used for automating the processing workflows in the Databricks environment.

This separates cloud data processing from the React website build and deployment process.

## Website Build

The frontend is built using:

```bash
cd website
npm ci
npm run build
```

The generated production files are located in:

```text
website/dist/
```

The deployment workflow uploads this build artifact to GitHub Pages.

---

# 19. Repository Structure

```text
NHA-5-020/
│
├── .github/
│   └── workflows/
│       └── deploy-website.yml
│
├── assets/
│   ├── screenshots/
│   │   ├── homepage.png
│   │   ├── product-comparison.png
│   │   ├── fake-deals.png
│   │   └── analytics-dashboard.png
│   │
│   ├── deal-hunter-banner.png
│   └── deal-hunter-workflow.jpeg
│
├── gold_layer/
│   ├── create_dealhunter_gold_db.sql
│   └── export_gold_to_json.py
│
├── scrappers/
│   ├── amazon/
│   ├── dream/
│   ├── dubai/
│   └── noon/
│
├── silver_database/
│   └── silver_database.ipynb
│
├── transformation/
│   └── transformation.ipynb
│
├── website/
│   ├── public/
│   │   └── data/
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── data/
│   │   ├── i18n/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── types/
│   │   └── utils/
│   ├── package.json
│   └── ...
│
└── README.md
```

---

# 20. Project Data Snapshot

The following figures come from the transformation notebook execution output. They represent a project processing snapshot, not a live count of the current production datasets.

## Source Dataset Snapshot

| Marketplace | Enriched Records |
|---|---:|
| Amazon Egypt | 2,789 |
| Noon | 5,105 |
| Dubai Phone | 709 |
| Dream 2000 | 790 |
| **Total** | **9,393** |

## Category Transformation Snapshot

| Category | Transformed Records |
|---|---:|
| Mobile Phones | 3,570 |
| Tablets | 939 |
| Laptops | 1,520 |
| Desktops | 76 |
| Monitors | 563 |
| TVs | 820 |
| Wearables | 1,727 |
| Styli | 178 |
| **Total** | **9,393** |

## Transformation Validation

<div align="center">

| Metric | Result |
|:---|:---:|
| Total Transformed Records | **9,393** |
| Unique `full_id` Values | **9,393** |
| Global `full_id` Uniqueness | **Passed** |
| Invalid `nan` Identifier Check | **Passed** |
| UUID Leakage Check | **Passed** |
| Laptop/Desktop RAM-Storage Validation | **Passed** |

</div>

---

# 21. Future Roadmap

The following improvements are planned for future development.

```mermaid
flowchart LR

    A["Current Platform"]
    B["Flask REST API"]
    C["Price Alerts"]
    D["Price Prediction"]
    E["User Authentication"]
    F["More Marketplaces"]
    G["Expanded Product Coverage"]

    A --> B --> C --> D
    D --> E
    E --> F
    F --> G

    style A fill:#14532D,stroke:#4ADE80,color:#fff
    style B fill:#1D4ED8,stroke:#93C5FD,color:#fff
    style C fill:#1D4ED8,stroke:#93C5FD,color:#fff
    style D fill:#713F12,stroke:#FDE68A,color:#fff
    style E fill:#374151,stroke:#CBD5E1,color:#fff
    style F fill:#374151,stroke:#CBD5E1,color:#fff
    style G fill:#374151,stroke:#CBD5E1,color:#fff
```

| Planned Enhancement | Objective |
|---|---|
| Flask REST API | Introduce a dedicated backend API layer |
| Price Alerts | Notify users when relevant price changes occur |
| Price Prediction | Explore future price trends using historical data |
| User Authentication | Support personalized user experiences |
| More Marketplaces | Expand data source coverage |
| More Product Categories | Increase product coverage |

---

# 22. Team

<div align="center">

## Digital Egypt Pioneers Initiative (DEPI)

**Data Engineering Track**

**Team 20 — Group ALX5_AIS5_S1**

**Instructor: Mohamed Hamed**

</div>

| Team Member | Role |
|---|---|
| Anas Ahmed | Data Engineer |
| Moustafa Taha | Data Engineer |
| Mazen Sabry | Data Engineer |
| Kareem Emara | Data Engineer |
| Ibrahiem Montaser | Data Engineer |

---

<div align="center">

# DEAL HUNTER

### From Raw Marketplace Data to Product Intelligence.

**Built as part of the Digital Egypt Pioneers Initiative.**

</div>
