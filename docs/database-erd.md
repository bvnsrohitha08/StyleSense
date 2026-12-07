# StyleSense Database Entity-Relationship Diagram

The diagram below illustrates all 19 application tables across the eight StyleSense feature modules and RAG metadata layer, including composite ownership foreign keys (`(id, user_id)`).

```mermaid
erDiagram
    users ||--o| style_dna : "has at most one"
    users ||--o{ user_aesthetics : "selects"
    aesthetics ||--o{ user_aesthetics : "categorizes"
    users ||--o{ body_analyses : "owns optional"
    users ||--o{ user_brands : "prefers"
    brands ||--o{ user_brands : "preferred by"
    users ||--o| preferences : "has at most one"

    users ||--o{ clothing_items : "owns"
    brands ||--o{ clothing_items : "optional brand (SET NULL)"

    users ||--o{ outfits : "owns"
    outfits ||--o{ outfit_items : "contains (CASCADE)"
    clothing_items ||--o{ outfit_items : "referenced in (RESTRICT)"
    users ||--o{ outfit_feedback : "rates"
    outfits ||--o{ outfit_feedback : "receives (CASCADE)"

    users ||--o{ conversations : "owns"
    conversations ||--o{ messages : "contains (CASCADE)"

    brands ||--o{ products : "optional brand (SET NULL)"
    users ||--o{ wishlist_items : "saves"
    products ||--o{ wishlist_items : "saved in"

    users ||--o{ calendar_events : "schedules"
    outfits ||--o{ calendar_events : "scheduled for (CASCADE)"

    users ||--o{ knowledge_documents : "owns private (nullable for shared)"
    knowledge_documents ||--o{ knowledge_chunks : "splits into (CASCADE)"

    users {
        int id PK
        string name
        string email UK "NOCASE"
        string password_hash
        bool is_active
        datetime created_at
        datetime updated_at
    }

    style_dna {
        int id PK
        int user_id FK,UK
        string user_type
        json preferred_colors
        text style_description
        datetime created_at
        datetime updated_at
    }

    aesthetics {
        int id PK
        string name UK
        text description
        text image_url
        datetime created_at
    }

    user_aesthetics {
        int user_id PK,FK
        int aesthetic_id PK,FK
        datetime created_at
    }

    body_analyses {
        int id PK
        int user_id FK
        text image_url "private ref"
        json proportion_summary
        text analysis_description
        bool user_confirmed
        datetime consent_at
        datetime created_at
        datetime updated_at
    }

    brands {
        int id PK
        string name UK
        text website
        text logo_url
        datetime created_at
    }

    user_brands {
        int user_id PK,FK
        int brand_id PK,FK
        datetime created_at
    }

    preferences {
        int id PK
        int user_id FK,UK
        json preferred_fabrics
        string preferred_fit
        json comfort_preferences
        int budget_min "minor units"
        int budget_max "minor units"
        string currency
        datetime created_at
        datetime updated_at
    }

    clothing_items {
        int id PK
        int user_id FK,UK "UK(id,user_id)"
        string name
        string category
        string subcategory
        string color
        string fabric
        int brand_id FK
        string size
        text image_url
        text ai_description
        json tags
        bool is_active
        datetime created_at
        datetime updated_at
    }

    outfits {
        int id PK
        int user_id FK,UK "UK(id,user_id)"
        string name
        string occasion
        text ai_reasoning
        bool is_saved
        datetime created_at
        datetime updated_at
    }

    outfit_items {
        int outfit_id PK,FK
        int clothing_item_id PK,FK
        int user_id FK
        datetime created_at
    }

    outfit_feedback {
        int id PK
        int user_id FK,UK "UK(user_id,outfit_id)"
        int outfit_id FK
        int rating "1..5"
        text comments
        datetime created_at
        datetime updated_at
    }

    conversations {
        int id PK
        int user_id FK
        string title
        datetime created_at
        datetime updated_at
    }

    messages {
        int id PK
        int conversation_id FK
        string role "user|assistant"
        text content
        text image_url
        datetime created_at
    }

    products {
        int id PK
        int brand_id FK
        string name
        string category
        text description
        int price "minor units"
        string currency
        text product_url UK
        text image_url
        string source
        datetime last_verified_at
        bool is_active
        datetime created_at
        datetime updated_at
    }

    wishlist_items {
        int user_id PK,FK
        int product_id PK,FK
        datetime created_at
    }

    calendar_events {
        int id PK
        int user_id FK
        int outfit_id FK
        string title
        date event_date
        string occasion
        text notes
        datetime created_at
        datetime updated_at
    }

    knowledge_documents {
        int id PK
        int user_id FK "nullable=shared"
        string title
        text source
        string source_type
        string content_hash
        string status
        datetime created_at
        datetime updated_at
    }

    knowledge_chunks {
        int id PK
        int document_id FK
        int chunk_index
        int vector_id
        string index_namespace
        text chunk_text
        string embedding_model
        datetime created_at
    }
```
