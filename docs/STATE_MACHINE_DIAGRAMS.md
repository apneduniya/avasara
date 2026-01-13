# Avasara State Machine Diagrams

This document outlines the core state machines of the Avasara platform, covering the lifecycle of opportunities, users, notifications, and system integration.

## 1. Opportunity Lifecycle
The opportunity lifecycle tracking how a listing goes from discovery to user interaction.

```mermaid
stateDiagram-v2
    [*] --> Discovery : Scheduler (12h) OR scrape.resource_hub queue
    
    state Discovery {
        [*] --> RawData : resource_hub.fetch() from API
        RawData --> Deduplicated : remove_existing_opportunities()
        Deduplicated --> StructuredData : LLM Extraction (OpportunityProcessor)
        StructuredData --> Verified : verify_opportunity_fields()
    }
    
    Discovery --> Saved : OpportunityService.save() to DB
    Saved --> Queued : Publish to rank.opportunity queue
    
    Queued --> Matching : Ranker consumes from queue
    
    state Matching {
        [*] --> FetchUsers : Get users with matching skills
        FetchUsers --> ScoreCalculation : Multi-factor weighted scoring
        ScoreCalculation --> ThresholdCheck : relevance_score >= 0.3
    }
    
    Matching --> NotificationIntent : Publish to notification.intent queue
    NotificationIntent --> PolicyCheck : Notifier consumes intent
    
    state PolicyCheck {
        [*] --> RateLimit : 5/hour, 20/day per user
        RateLimit --> BudgetCheck : Within daily budget (10/day)
        BudgetCheck --> FrequencyCheck : realtime/daily/weekly
    }
    
    PolicyCheck --> Dropped : Policy failed
    Dropped --> [*]
    
    PolicyCheck --> Rendered : Policy passed, build message
    Rendered --> DeliveryQueued : Publish to opportunity_notifications queue
    DeliveryQueued --> Sent : Telegram Bot sends message
    
    Sent --> Interaction : User receives notification
    
    state Interaction {
        [*] --> Viewed : User sees opportunity
        Viewed --> Liked : 👍 Helpful button
        Viewed --> Disliked : 👎 Not relevant button
        Viewed --> Saved : 💾 Save button
        Liked --> FeedbackProcessed
        Disliked --> FeedbackProcessed
        Saved --> FeedbackProcessed
    }
    
    FeedbackProcessed --> RecomputeTriggered : background.process_feedback queue
    
    Saved --> Expired : Deadline reached
    Expired --> Inactive : active=False
    Inactive --> [*]
```

## 2. User Lifecycle
The journey of a user from registration to active engagement.

```mermaid
stateDiagram-v2
    [*] --> Unregistered
    Unregistered --> Authenticated : Better Auth (Email OTP / Google OAuth)
    
    state Onboarding {
        [*] --> BasicInfo : full_name, email
        BasicInfo --> ProfessionalStatus : student/employed/freelancer/etc
        ProfessionalStatus --> SkillsSelection : key_skills list
        SkillsSelection --> LocationSetup : city, country
        LocationSetup --> NotificationPrefs : telegram_username, is_telegram, is_mail
        NotificationPrefs --> CurrencyInferred : preferred_currency from country
        CurrencyInferred --> Completion
    }
    
    Authenticated --> Onboarding : POST /users/onboarding
    Onboarding --> RecomputeTriggered : Publish to background.recompute_for_user
    RecomputeTriggered --> Active : onboarding_completed=True
    
    state Active {
        [*] --> ReceivingMatches : Personalized opportunities cached
        ReceivingMatches --> Interacting : Likes/Dislikes/Views
        Interacting --> FeedbackQueued : background.process_feedback
        FeedbackQueued --> Recomputing : Feedback patterns extracted
        Recomputing --> ReceivingMatches : Cache refreshed
    }
    
    Active --> TelegramConnecting : /start connect_telegram
    TelegramConnecting --> TelegramConnected : chat_id stored in profile
    TelegramConnected --> Active
    
    Active --> Paused : /pause command (notifications_paused=True)
    Paused --> Active : /resume command (notifications_paused=False)
    
    state FrequencyControl {
        Realtime : Instant alerts
        Daily : Digest at 9 AM
        Weekly : Summary on Mondays
    }
    
    Active --> FrequencyControl : /daily, /realtime, /weekly commands
    FrequencyControl --> Active
    
    Active --> ProfileUpdated : Skills/currency changed
    ProfileUpdated --> RecomputeTriggered
    
    Active --> Inactive : 30+ days no activity
    Inactive --> Active : User logs back in / interacts
    
    Active --> [*] : Account deletion
```

## 3. Notification Delivery Pipeline
The process of delivering matches to users across different channels.

```mermaid
stateDiagram-v2
    [*] --> IntentCreated : Ranker publishes to notification.intent
    
    IntentCreated --> IntentConsumed : Notifier consumes from queue
    
    state IntentPayload {
        user_id
        opportunity_id
        relevance_score
        matched_skills
        opportunity_type
        location_match
    }
    
    IntentConsumed --> UserLookup : Fetch user profile
    UserLookup --> OpportunityLookup : Fetch opportunity details
    
    OpportunityLookup --> PolicyCheck : Apply notification policies
    
    state PolicyCheck {
        [*] --> RateLimitCheck : Redis-backed (5/hr, 20/day)
        RateLimitCheck --> RateLimitFallback : Local cache if Redis unavailable
        RateLimitCheck --> BudgetCheck : 10 notifications/day limit
        RateLimitFallback --> BudgetCheck
        BudgetCheck --> FrequencyCheck : User preference check
        FrequencyCheck --> PauseCheck : notifications_paused flag
        PauseCheck --> Passed : All checks green
    }
    
    PolicyCheck --> Dropped : Policy failed
    Dropped --> MetricsUpdated : Track drop reason
    MetricsUpdated --> [*]
    
    PolicyCheck --> MessageBuilding : Policy passed
    
    state MessageBuilding {
        [*] --> FormatMarkdown : Title, platform, type
        FormatMarkdown --> AddMatchScore : Relevance percentage
        AddMatchScore --> AddReward : Amount + currency
        AddReward --> AddDeepLink : Opportunity URL
        AddDeepLink --> AddButtons : Feedback inline buttons
    }
    
    MessageBuilding --> DeliveryQueued : Publish to opportunity_notifications
    
    state DeliveryPayload {
        username
        message
        opportunity_id
        matched_skills
        timestamp
    }
    
    DeliveryQueued --> TelegramBotConsumes : Bot receives from queue
    TelegramBotConsumes --> ChatIdLookup : Fetch user's chat_id
    ChatIdLookup --> MessageSent : bot.send_message()
    
    MessageSent --> Delivered : Telegram API confirms
    Delivered --> UserInteracts : User clicks button
    
    UserInteracts --> FeedbackSubmitted : POST /opportunities/{id}/feedback
    FeedbackSubmitted --> FeedbackQueued : background.process_feedback
    FeedbackQueued --> [*]
```

## 4. Feedback Processing Pipeline
How user interactions are processed and used for personalization.

```mermaid
stateDiagram-v2
    [*] --> FeedbackReceived : User interacts (like/dislike/view)
    
    state FeedbackSources {
        WebApp : Toggle buttons on web
        TelegramBot : Inline feedback buttons
        APIEndpoint : POST /opportunities/{id}/feedback
    }
    
    FeedbackReceived --> APIProcesses : API receives interaction
    
    state APIProcessing {
        [*] --> StoreInteraction : Save to user_opportunity_interactions
        StoreInteraction --> PublishEvent : background.process_feedback queue
    }
    
    APIProcesses --> BackgroundConsumes : Background worker processes
    
    state BackgroundProcessing {
        [*] --> ValidatePayload
        ValidatePayload --> PersistFeedback : Store in database
        PersistFeedback --> CheckThreshold : Enough feedback for recompute?
        CheckThreshold --> TriggerRecompute : Yes - publish recompute event
        CheckThreshold --> Complete : No - just persist
    }
    
    TriggerRecompute --> RecomputeQueued : background.recompute_for_user
    
    state Recomputation {
        [*] --> FetchProfile : Get user skills, preferences
        FetchProfile --> ColdStartCheck : < 3 skills?
        ColdStartCheck --> TrendingOpps : Yes - return trending
        ColdStartCheck --> MatchOpps : No - match by skills
        MatchOpps --> ExtractPatterns : Analyze feedback history
        ExtractPatterns --> ApplyRanking : Weighted scoring
        ApplyRanking --> FormatCurrency : Convert to preferred currency
        FormatCurrency --> CacheResult : Store in Redis
    }
    
    Recomputation --> Complete
    Complete --> [*]
```

## 5. System Integration (Event Flow)
How microservices communicate via RabbitMQ events.

```mermaid
graph TD
    subgraph "Discovery Layer"
        SCHED[Scheduler - 12h cron] --> S[Scraper Service]
        SQ[scrape.resource_hub queue] --> S
    end
    
    subgraph "Processing Layer"
        S -- "rank.opportunity" --> R[Ranker Service]
        R -- "notification.intent" --> N[Notifier Service]
    end
    
    subgraph "Delivery Layer"
        N -- "opportunity_notifications" --> T[Telegram Bot]
        T -- "Telegram API" --> TG((Telegram))
    end
    
    subgraph "Interaction Layer"
        U((User)) -- "Web/Bot interaction" --> API[API Service]
        TG -- "Callback buttons" --> T
        T -- "POST /feedback" --> API
    end
    
    subgraph "Background Layer"
        API -- "background.process_feedback" --> B[Background Tasks]
        API -- "background.recompute_for_user" --> B
        B -- "Updates Redis Cache" --> CACHE[(Redis)]
        B -- "Persists to DB" --> DB[(PostgreSQL)]
    end
    
    subgraph "Data Stores"
        S --> DB
        R --> DB
        API --> DB
        API --> CACHE
    end
```

## 6. Queue Reference Table

| Queue Name | Producer | Consumer | Payload |
|------------|----------|----------|---------|
| `scrape.resource_hub` | Manual trigger / Admin | Scraper | `{platform, force_refresh}` |
| `rank.opportunity` | Scraper | Ranker | `RankOpportunityPayload` |
| `notification.intent` | Ranker | Notifier | `NotificationIntentPayload` |
| `opportunity_notifications` | Notifier | Telegram Bot | `OpportunityNotificationPayload` |
| `background.process_feedback` | API | Background Tasks | `ProcessFeedbackPayload` |
| `background.recompute_for_user` | API / Background | Background Tasks | `RecomputeForUserPayload` |

All queues have corresponding `*_dlq` dead-letter queues for error handling.

## 7. Ranking Algorithm Weights

The ranker uses a multi-factor weighted scoring system:

| Factor | Weight | Description |
|--------|--------|-------------|
| Skill Match | 40% | % of opportunity skills user has |
| Quality Signals | 20% | Featured (1.5x), Verified (1.3x), Exclusive (1.2x) |
| Freshness | 15% | Exponential decay, 7-day half-life |
| Deadline Urgency | 15% | Higher score for approaching deadlines |
| Reward Value | 10% | Logarithmic z-score normalization |

**Threshold**: Only opportunities with `relevance_score >= 0.3` (30%) trigger notifications.

---
*Last Updated: January 13, 2026*
