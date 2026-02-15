# Design Document: Product Launch Intelligence System

## Overview

The Product Launch Intelligence System is a production-ready, multi-agent AI platform that autonomously generates optimized product launch strategies. The system employs a microservices-inspired architecture with five specialized agents orchestrated through LangGraph, backed by PostgreSQL for structured data and FAISS for vector embeddings, exposed through a FastAPI backend, and visualized via a React dashboard.

### Key Design Principles

1. **Modularity**: Each agent operates independently with clear interfaces
2. **Asynchronicity**: Non-blocking operations throughout the pipeline
3. **Resilience**: Graceful degradation when components fail
4. **Scalability**: Horizontal scaling of agent workers
5. **Observability**: Comprehensive logging and metrics
6. **Academic Rigor**: Reproducible experiments and documented methodologies

### Technology Stack

**Backend:**
- Python 3.11+ (async/await support)
- FastAPI (REST API framework)
- LangGraph (agent orchestration)
- Pydantic (data validation)
- SQLAlchemy (ORM)
- Celery (task queue)
- Redis (caching and task broker)

**Machine Learning:**
- HuggingFace Transformers (BERT for sentiment)
- Prophet (time series forecasting)
- Scikit-learn (preprocessing, evaluation)
- NLTK/spaCy (NLP preprocessing)
- BERTopic (topic modeling)

**Data Storage:**
- PostgreSQL 15+ (relational data)
- FAISS (vector embeddings)
- Redis (caching, sessions)

**Frontend:**
- React 18+ with TypeScript
- Recharts (visualizations)
- TanStack Query (data fetching)
- Tailwind CSS (styling)

**DevOps:**
- Docker & Docker Compose
- pytest (testing)
- GitHub Actions (CI/CD)

## Architecture

### System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         User Interface                          │
│                    (React Dashboard)                            │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTPS/REST
┌────────────────────────────▼────────────────────────────────────┐
│                      FastAPI Backend                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │   Auth       │  │   Strategy   │  │   Session    │         │
│  │   Service    │  │   Service    │  │   Service    │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                   Agent Orchestrator                            │
│                      (LangGraph)                                │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │                    Agent Graph                          │  │
│  │                                                         │  │
│  │  ┌──────────┐    ┌──────────┐    ┌──────────┐        │  │
│  │  │ Market   │───▶│Consumer  │───▶│Forecast  │        │  │
│  │  │Intelligence   │ Insight  │    │  Agent   │        │  │
│  │  └──────────┘    └──────────┘    └──────────┘        │  │
│  │       │               │                │              │  │
│  │       └───────────────┴────────────────┘              │  │
│  │                       │                               │  │
│  │                       ▼                               │  │
│  │              ┌──────────────┐                        │  │
│  │              │  Strategy    │                        │  │
│  │              │  Planning    │                        │  │
│  │              └──────┬───────┘                        │  │
│  │                     │                                │  │
│  │                     ▼                                │  │
│  │              ┌──────────────┐                        │  │
│  │              │ Reflection   │                        │  │
│  │              │   Agent      │                        │  │
│  │              └──────────────┘                        │  │
│  └─────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
┌───────▼────────┐  ┌────────▼────────┐  ┌───────▼────────┐
│   PostgreSQL   │  │     FAISS       │  │     Redis      │
│   (Relational) │  │   (Vectors)     │  │   (Cache)      │
└────────────────┘  └─────────────────┘  └────────────────┘
        │                    │                    │
        └────────────────────┴────────────────────┘
                             │
                    ┌────────▼────────┐
                    │  External APIs  │
                    │  - NewsAPI      │
                    │  - Google Trends│
                    └─────────────────┘
```

### Agent Orchestration Flow

The system uses LangGraph to define a directed acyclic graph (DAG) of agent execution:

1. **Parallel Phase**: Market Intelligence, Consumer Insight, and Forecasting agents execute concurrently
2. **Aggregation Phase**: Strategy Planning agent waits for all three agents to complete
3. **Validation Phase**: Reflection agent evaluates strategy consistency
4. **Iteration Phase**: If validation fails, loop back to Strategy Planning (max 3 iterations)
5. **Completion Phase**: Return final strategy with confidence scores

### Data Flow

```
User Input → Validation → Task Creation → Agent Orchestration
                                                │
                    ┌───────────────────────────┼───────────────────────────┐
                    │                           │                           │
            Market Intelligence         Consumer Insight            Forecasting
                    │                           │                           │
                    └───────────────────────────┴───────────────────────────┘
                                                │
                                        Strategy Planning
                                                │
                                          Reflection
                                                │
                                    ┌───────────┴───────────┐
                                    │                       │
                              Valid Strategy          Needs Refinement
                                    │                       │
                              Final Output            (Loop back, max 3x)
```

## Components and Interfaces

### 1. Market Intelligence Agent

**Purpose**: Collect and analyze market trends, competitor data, and demand signals.

**Inputs:**
```python
class MarketIntelligenceInput(BaseModel):
    product_category: str
    target_market: str
    competitor_brands: Optional[List[str]] = None
    lookback_days: int = 90
```

**Outputs:**
```python
class MarketIntelligenceOutput(BaseModel):
    news_articles: List[NewsArticle]
    competitor_launches: List[CompetitorLaunch]
    trend_data: TrendAnalysis
    demand_signals: List[DemandSignal]
    embeddings_stored: int
    market_opportunity_score: float  # 0-100
    competitor_saturation_index: float  # 0-100
    confidence: float  # 0-1
```

**Core Operations:**

1. **News Scraping**
   - Use NewsAPI with category and keyword filters
   - Extract: title, description, published_date, source, url
   - Rate limiting: 100 requests/day (free tier)
   - Fallback: Use cached data if API fails

2. **Competitor Analysis**
   - Parse news articles for competitor product launches
   - Extract: brand, product_name, launch_date, price_point, positioning
   - Use NER (Named Entity Recognition) to identify brands and products
   - Store in PostgreSQL with normalized schema

3. **Google Trends Integration**
   - Query pytrends library for interest over time
   - Keywords: product_category + related terms
   - Timeframe: last 12 months
   - Geographic: based on target_market
   - Calculate trend momentum (slope of last 3 months)

4. **Embedding Generation**
   - Use sentence-transformers (all-MiniLM-L6-v2)
   - Generate embeddings for: news articles, product descriptions
   - Store in FAISS index with metadata
   - Enable semantic search for similar products/markets

5. **Demand Signal Detection**
   - Aggregate: search volume trends, news frequency, social mentions
   - Calculate composite demand score
   - Identify: emerging trends, declining interest, seasonal patterns

**Implementation Details:**

```python
class MarketIntelligenceAgent:
    def __init__(self, news_api_key: str, db_session: Session, vector_store: FAISSStore):
        self.news_client = NewsAPIClient(api_key=news_api_key)
        self.trends_client = TrendReq()
        self.db = db_session
        self.vector_store = vector_store
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
    
    async def execute(self, input_data: MarketIntelligenceInput) -> MarketIntelligenceOutput:
        # Parallel execution of data collection
        news_task = self.fetch_news(input_data.product_category)
        trends_task = self.fetch_trends(input_data.product_category, input_data.target_market)
        
        news_articles, trend_data = await asyncio.gather(news_task, trends_task)
        
        # Sequential processing
        competitor_launches = self.extract_competitors(news_articles)
        demand_signals = self.analyze_demand(trend_data, news_articles)
        embeddings_count = await self.store_embeddings(news_articles)
        
        # Scoring
        opportunity_score = self.calculate_opportunity_score(trend_data, demand_signals)
        saturation_index = self.calculate_saturation_index(competitor_launches, trend_data)
        
        return MarketIntelligenceOutput(...)
```

### 2. Consumer Insight Agent

**Purpose**: Analyze consumer sentiment, extract pain points, and identify market needs.

**Inputs:**
```python
class ConsumerInsightInput(BaseModel):
    product_category: str
    review_sources: List[str]  # e.g., ["amazon", "kaggle_dataset"]
    sample_size: int = 1000
    min_review_length: int = 50
```

**Outputs:**
```python
class ConsumerInsightOutput(BaseModel):
    sentiment_distribution: Dict[str, float]  # {positive: 0.6, neutral: 0.2, negative: 0.2}
    consumer_sentiment_score: float  # 0-1
    top_pain_points: List[PainPoint]  # Top 5 with frequency and intensity
    feature_requests: List[FeatureRequest]
    topics: List[Topic]  # From topic modeling
    sentiment_accuracy: Optional[float]  # If ground truth available
    confidence: float  # 0-1
```

**Core Operations:**

1. **Data Collection**
   - Load Amazon Product Reviews dataset (filtered by category)
   - Support CSV/JSON formats from Kaggle
   - Filter: minimum review length, language=English
   - Sample: stratified sampling if dataset > sample_size

2. **Sentiment Analysis**
   - Model: distilbert-base-uncased-finetuned-sst-2-english
   - Classify: positive, negative (convert to 3-class with neutral threshold)
   - Batch processing: 32 reviews per batch
   - Output: label + confidence score per review
   - Aggregate: weighted average by confidence

3. **Pain Point Extraction**
   - Use spaCy for dependency parsing
   - Identify negative sentiment phrases with noun chunks
   - Extract patterns: "problem with X", "X doesn't work", "wish X was better"
   - Rank by: frequency × sentiment intensity
   - Return top 5 with example quotes

4. **Topic Modeling**
   - Use BERTopic for coherent topic extraction
   - Preprocess: remove stopwords, lemmatization
   - Parameters: min_topic_size=10, nr_topics=10
   - Output: topic labels, representative documents, topic distribution

5. **Feature Request Identification**
   - Pattern matching: "would like", "should have", "needs to"
   - Extract noun phrases following these patterns
   - Deduplicate using semantic similarity (embedding cosine > 0.85)
   - Rank by frequency

**Implementation Details:**

```python
class ConsumerInsightAgent:
    def __init__(self, db_session: Session):
        self.db = db_session
        self.sentiment_model = pipeline("sentiment-analysis", 
                                       model="distilbert-base-uncased-finetuned-sst-2-english")
        self.nlp = spacy.load("en_core_web_sm")
        self.topic_model = BERTopic()
    
    async def execute(self, input_data: ConsumerInsightInput) -> ConsumerInsightOutput:
        # Load reviews
        reviews = await self.load_reviews(input_data)
        
        # Parallel sentiment analysis (batched)
        sentiments = await self.analyze_sentiment_batch(reviews)
        
        # Sequential analysis
        pain_points = self.extract_pain_points(reviews, sentiments)
        feature_requests = self.extract_feature_requests(reviews)
        topics = self.perform_topic_modeling(reviews)
        
        # Aggregate scoring
        sentiment_score = self.calculate_sentiment_score(sentiments)
        
        return ConsumerInsightOutput(...)
```

### 3. Forecasting Agent

**Purpose**: Predict demand, assess risk, and provide quantitative projections.

**Inputs:**
```python
class ForecastingInput(BaseModel):
    product_category: str
    historical_data: Optional[List[DataPoint]] = None  # If available
    forecast_horizon: int = 12  # months
    use_synthetic: bool = True  # If historical_data is None
```

**Outputs:**
```python
class ForecastingOutput(BaseModel):
    demand_forecast: List[ForecastPoint]  # Monthly predictions
    prediction_intervals: Dict[str, List[Tuple[float, float]]]  # 80%, 95%
    growth_rate: float  # Percentage
    risk_assessment: RiskAssessment
    forecast_metrics: Optional[ForecastMetrics]  # RMSE, MAE, MAPE if validation data exists
    confidence: float  # 0-1
```

**Core Operations:**

1. **Data Preparation**
   - If historical_data provided: validate, clean, handle missing values
   - If no historical_data: generate synthetic data using comparable products
   - Synthetic generation: use category averages + noise
   - Resample to monthly frequency
   - Train/test split: 80/20 for validation

2. **Model Selection**
   - Primary: Prophet (handles seasonality, holidays, trend changes)
   - Fallback: ARIMA (if Prophet fails to converge)
   - Experimental: LSTM (if sufficient data, >24 months)
   - Selection criteria: AIC, BIC, cross-validation RMSE

3. **Forecasting**
   - Prophet configuration:
     - yearly_seasonality=True
     - weekly_seasonality=False
     - daily_seasonality=False
     - changepoint_prior_scale=0.05 (moderate flexibility)
   - Generate point forecasts + uncertainty intervals
   - Forecast horizon: 12 months ahead

4. **Growth Rate Calculation**
   - Compare: average of last 3 forecasted months vs. last 3 historical months
   - Formula: ((forecast_avg - historical_avg) / historical_avg) × 100
   - Classify: high growth (>20%), moderate (5-20%), low (<5%), declining (<0%)

5. **Risk Assessment**
   - Market saturation risk: based on competitor_saturation_index
   - Demand volatility risk: coefficient of variation of forecast
   - Competitive pressure risk: number of recent competitor launches
   - Aggregate into composite risk score (0-1)

**Implementation Details:**

```python
class ForecastingAgent:
    def __init__(self, db_session: Session):
        self.db = db_session
    
    async def execute(self, input_data: ForecastingInput) -> ForecastingOutput:
        # Prepare data
        if input_data.historical_data:
            df = self.prepare_historical_data(input_data.historical_data)
        else:
            df = await self.generate_synthetic_data(input_data.product_category)
        
        # Train model
        model = Prophet()
        model.fit(df)
        
        # Generate forecast
        future = model.make_future_dataframe(periods=input_data.forecast_horizon, freq='M')
        forecast = model.predict(future)
        
        # Calculate metrics
        growth_rate = self.calculate_growth_rate(df, forecast)
        risk_assessment = await self.assess_risk(input_data.product_category, forecast)
        
        # Validation metrics if test data available
        metrics = self.calculate_metrics(df, forecast) if len(df) > 12 else None
        
        return ForecastingOutput(...)
```

### 4. Strategy Planning Agent

**Purpose**: Aggregate intelligence and generate comprehensive launch strategy.

**Inputs:**
```python
class StrategyPlanningInput(BaseModel):
    user_input: UserInput  # Original user request
    market_intelligence: MarketIntelligenceOutput
    consumer_insight: ConsumerInsightOutput
    forecasting: ForecastingOutput
```

**Outputs:**
```python
class LaunchStrategy(BaseModel):
    optimal_launch_window: LaunchWindow
    pricing_strategy: PricingStrategy
    target_demographic: TargetDemographic
    marketing_channels: List[MarketingChannel]
    revenue_projection: RevenueProjection
    market_opportunity_score: float
    competitor_saturation_index: float
    consumer_sentiment_score: float
    risk_assessment: RiskAssessment
    confidence_score: float
    executive_summary: str
    data_sources: List[str]
```

**Core Operations:**

1. **Launch Timing Optimization**
   - Analyze trend momentum from market intelligence
   - Avoid competitor launch windows (±2 months)
   - Consider seasonal patterns from forecasting
   - Account for user timeline constraints
   - Output: month + year + rationale

2. **Pricing Strategy**
   - Analyze competitor price points
   - Consider consumer sentiment (willingness to pay indicators)
   - Factor in budget constraints
   - Recommend: price point, pricing model (subscription/one-time), positioning (premium/value/mid-tier)
   - Include: competitive comparison, price elasticity estimate

3. **Target Demographic**
   - Extract from consumer insights: age patterns, income indicators
   - Use market intelligence: geographic trends
   - Synthesize: age range, income level, geographic focus, psychographic profile
   - Prioritize: primary vs. secondary segments

4. **Marketing Channel Recommendation**
   - Rank channels by: target demographic fit, ROI potential, budget efficiency
   - Channels: social media (platform-specific), content marketing, paid search, influencer, email, traditional
   - For each: expected reach, estimated cost, conversion rate estimate
   - Top 5 ranked by expected ROI

5. **Revenue Projection**
   - Use demand forecast as baseline
   - Apply: pricing strategy, market penetration assumptions
   - Calculate: best-case (90th percentile), expected (50th percentile), worst-case (10th percentile)
   - Include: monthly breakdown, cumulative revenue, break-even analysis

6. **Confidence Scoring**
   - Aggregate confidence from all agents
   - Weight by: data quality, model performance, consistency
   - Formula: weighted_average([market_conf, consumer_conf, forecast_conf, consistency_score])
   - Penalize: data gaps, high uncertainty, contradictions

7. **Executive Summary Generation**
   - Use LLM (GPT-3.5 or Llama) to generate human-readable summary
   - Template: market opportunity, key insights, recommendations, risks, confidence
   - Length: 300-500 words
   - Tone: professional, data-driven, actionable

**Implementation Details:**

```python
class StrategyPlanningAgent:
    def __init__(self, db_session: Session, llm_client: Optional[LLMClient] = None):
        self.db = db_session
        self.llm = llm_client
    
    async def execute(self, input_data: StrategyPlanningInput) -> LaunchStrategy:
        # Parallel strategy component generation
        launch_window_task = self.determine_launch_window(
            input_data.market_intelligence, 
            input_data.forecasting
        )
        pricing_task = self.determine_pricing(
            input_data.market_intelligence,
            input_data.consumer_insight,
            input_data.user_input.budget_range
        )
        demographic_task = self.determine_target_demographic(
            input_data.consumer_insight,
            input_data.market_intelligence
        )
        
        launch_window, pricing, demographic = await asyncio.gather(
            launch_window_task, pricing_task, demographic_task
        )
        
        # Sequential dependent operations
        marketing_channels = self.recommend_marketing_channels(demographic, pricing)
        revenue_projection = self.project_revenue(
            input_data.forecasting, pricing, marketing_channels
        )
        
        # Aggregate scoring
        confidence_score = self.calculate_confidence(input_data)
        
        # Generate summary
        executive_summary = await self.generate_summary(
            launch_window, pricing, demographic, marketing_channels, revenue_projection
        )
        
        return LaunchStrategy(...)
```

### 5. Reflection Agent

**Purpose**: Validate strategy consistency, detect contradictions, and refine output.

**Inputs:**
```python
class ReflectionInput(BaseModel):
    strategy: LaunchStrategy
    source_data: StrategyPlanningInput  # Access to underlying data
    iteration: int  # Current iteration number
```

**Outputs:**
```python
class ReflectionOutput(BaseModel):
    is_valid: bool
    consistency_score: float  # 0-1
    contradictions: List[Contradiction]
    data_gaps: List[DataGap]
    refinement_suggestions: List[str]
    confidence_adjustment: float  # Multiplier for confidence_score
    should_iterate: bool
```

**Core Operations:**

1. **Consistency Validation**
   - Check pricing vs. positioning alignment
     - Premium pricing requires high-quality positioning
     - Value pricing requires cost-efficiency messaging
   - Check demographic vs. channel alignment
     - Young demographic → social media heavy
     - B2B demographic → LinkedIn, content marketing
   - Check timing vs. seasonality
     - Launch window aligns with demand peaks
   - Score: 1.0 if all consistent, penalize 0.2 per inconsistency

2. **Contradiction Detection**
   - Identify logical conflicts:
     - High saturation + high opportunity score
     - Negative sentiment + premium pricing
     - Low forecast + aggressive revenue projection
   - Severity levels: critical, major, minor
   - Critical contradictions → must iterate

3. **Data Quality Assessment**
   - Check completeness: all required fields populated
   - Check confidence thresholds: all agent confidences > 0.3
   - Check data freshness: market data < 7 days old
   - Identify gaps: missing competitor data, insufficient reviews, no historical data

4. **Refinement Logic**
   - If contradictions found: suggest specific adjustments
   - If data gaps: request additional data collection
   - If low confidence: recommend conservative strategy adjustments
   - Generate actionable refinement suggestions

5. **Iteration Decision**
   - Iterate if: critical contradictions OR consistency_score < 0.7 OR confidence < 0.4
   - Max iterations: 3
   - If max reached: return best available strategy with warnings

**Implementation Details:**
