"""Build the reading site in ./site from the deep-dive pages.

Each course lists its lessons (source page → output file). For every lesson the script extracts the
content sections, page styles and simulator scripts, rewrites links, and wraps them in the site shell
(top bar, chapter outline on the left, content column, on-this-page panel, sticky bottom lesson bar).
It also writes, Educative-style, a landing page per course (what you will learn, chapters accordion, progress)
and a course catalog home page with an A–Z index, plus the search data. Source pages are not modified.
Chapters are declared per course as (title, first lesson number); later lessons fall into the last chapter.

Run:  python build_site.py
"""
import html
import json
import os
import posixpath
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'site')

COURSES = [
    {
        'id': 'net', 'dir': 'dotnet', 'title': '.NET & C#', 'icon': '⚙️', 'abbr': 'N',
        'desc': 'The C# and .NET runtime knowledge senior interviews probe: the CLR, JIT and type system, modern C#, LINQ, '
                'collections, exceptions, async/await, parallelism, the garbage collector, memory leaks, high-performance code '
                'with Span and pooling, EF Core, Native AOT and real production scenarios. Simulators and model answers in every lesson.',
        'lessons': [
            ('01-dotnet-csharp/runtime-types.html', '01-runtime-types.html', 'CLR, JIT & the type system'),
            ('01-dotnet-csharp/modern-csharp.html', '02-modern-csharp.html', 'Modern C#: records, patterns & variance'),
            ('01-dotnet-csharp/linq-delegates.html', '03-linq-delegates.html', 'LINQ, delegates & expression trees'),
            ('01-dotnet-csharp/collections.html', '04-collections.html', 'Collections & generics'),
            ('01-dotnet-csharp/exceptions-disposal.html', '05-exceptions-disposal.html', 'Exceptions, disposal & resources'),
            ('01-dotnet-csharp/async-await.html', '06-async-await.html', 'async/await & Task in depth'),
            ('01-dotnet-csharp/parallel-concurrency.html', '07-parallel-concurrency.html', 'Parallelism & synchronization'),
            ('01-dotnet-csharp/gc-internals.html', '08-gc-internals.html', 'Garbage collector internals'),
            ('01-dotnet-csharp/memory-leaks.html', '09-memory-leaks.html', 'Memory leaks: cause, find, fix'),
            ('01-dotnet-csharp/high-performance.html', '10-high-performance.html', 'High-performance C#: Span, pooling, ValueTask'),
            ('01-dotnet-csharp/ef-core.html', '11-ef-core.html', 'EF Core in production'),
            ('01-dotnet-csharp/startup-aot.html', '12-startup-aot.html', 'Startup, trimming & Native AOT'),
            ('01-dotnet-csharp/dotnet-scenarios.html', '13-dotnet-scenarios.html', '.NET production scenarios'),
        ],
        'chapters': [('Runtime & language', 1), ('Concurrency', 6), ('Memory & performance', 8), ('Data & deployment', 11), ('Interview practice', 13)],
        'learn': ['Explain the CLR, JIT tiers, value vs reference types and boxing', 'Use records, pattern matching and generic variance correctly',
                  'Reason about LINQ deferred execution and expression trees', 'Write correct async code and avoid deadlocks and starvation',
                  'Explain GC generations, LOH and GC modes, and hunt memory leaks', 'Cut allocations with Span, pooling and ValueTask, and prove it with benchmarks',
                  'Make EF Core fast: tracking, N+1, compiled queries, concurrency', 'Debug production .NET problems the way interviewers expect'],
        'upcoming': [],
    },
    {
        'id': 'asp', 'dir': 'aspnet-core', 'title': 'ASP.NET Core', 'icon': '🌐', 'abbr': 'A',
        'desc': 'Build production-grade web APIs with ASP.NET Core: hosting, configuration and DI, the middleware pipeline, routing and '
                'Minimal APIs, authentication and authorization, errors, logging and OpenTelemetry, caching and rate limiting, '
                'HttpClientFactory and resilience, background services, API versioning, multi-tenancy and production scenarios on Azure and AWS.',
        'lessons': [
            ('02-aspnet-core/hosting-di.html', '01-hosting-di.html', 'Hosting, configuration & DI'),
            ('02-aspnet-core/request-pipeline.html', '02-request-pipeline.html', 'Request pipeline & middleware'),
            ('02-aspnet-core/routing-apis.html', '03-routing-apis.html', 'Routing, Minimal APIs & binding'),
            ('02-aspnet-core/auth.html', '04-auth.html', 'Authentication & authorization'),
            ('02-aspnet-core/errors-observability.html', '05-errors-observability.html', 'Errors, logging & OpenTelemetry'),
            ('02-aspnet-core/caching-ratelimiting.html', '06-caching-ratelimiting.html', 'Caching & rate limiting'),
            ('02-aspnet-core/httpclient-resilience.html', '07-httpclient-resilience.html', 'HttpClient, resilience, gRPC & SignalR'),
            ('02-aspnet-core/background-services.html', '08-background-services.html', 'Background services & shutdown'),
            ('02-aspnet-core/api-design.html', '09-api-design.html', 'API design, YARP & multi-tenancy'),
            ('02-aspnet-core/aspnet-scenarios.html', '10-aspnet-scenarios.html', 'ASP.NET Core production scenarios'),
        ],
        'chapters': [('Foundations', 1), ('Security', 4), ('Production features', 5), ('Architecture', 9), ('Interview practice', 10)],
        'learn': ['Wire hosting, configuration, Options and DI lifetimes without captive dependencies', 'Order middleware correctly and know filters vs middleware',
                  'Choose Minimal APIs or controllers; master routing, binding and validation', 'Secure APIs with JWT, OAuth2 / OIDC, policies and claims',
                  'Return ProblemDetails, log with structure and trace with OpenTelemetry', 'Add output caching, Redis and rate limiting the right way',
                  'Call other services safely with HttpClientFactory and resilience pipelines', 'Run background work and shut down gracefully on Kubernetes'],
        'upcoming': [],
    },
    {
        'id': 'k8s', 'dir': 'k8s', 'title': 'Docker & Kubernetes', 'icon': '☸️', 'abbr': 'K',
        'desc': 'From container images to production clusters on AKS and EKS: workloads, pod lifecycle, networking, '
                'secrets, security, monitoring, autoscaling, upgrades, GitOps and real incident scenarios. '
                'Every lesson has interactive simulators and interview Q&A.',
        'lessons': [
            ('17-kubernetes-docker/docker-images.html', '01-docker-images.html', 'Docker images done right'),
            ('17-kubernetes-docker/k8s-fundamentals.html', '02-kubernetes-fundamentals.html', 'Kubernetes fundamentals'),
            ('17-kubernetes-docker/pod-lifecycle.html', '03-pod-lifecycle.html', 'Pod lifecycle: probes, sidecars, shutdown'),
            ('17-kubernetes-docker/networking-ingress.html', '04-networking-ingress.html', 'Networking & ingress'),
            ('17-kubernetes-docker/secrets-management.html', '05-secrets-management.html', 'Secrets management'),
            ('17-kubernetes-docker/cluster-security.html', '06-cluster-security.html', 'Cluster security'),
            ('17-kubernetes-docker/monitoring.html', '07-monitoring-logging.html', 'Monitoring & logging'),
            ('05-microservices/autoscaling-aks.html', '08-autoscaling.html', 'Autoscaling: HPA, KEDA, cluster autoscaler'),
            ('17-kubernetes-docker/aks-vs-eks.html', '09-aks-vs-eks.html', 'AKS vs EKS'),
            ('17-kubernetes-docker/deployments-gitops.html', '10-deployments-gitops.html', 'Deployments: Helm, Kustomize, GitOps'),
            ('17-kubernetes-docker/k8s-scenarios.html', '11-scenario-questions.html', 'Scenario interview questions'),
        ],
        # chapters: (title, number of the first lesson in the chapter)
        'chapters': [('Containers', 1), ('Kubernetes core', 2), ('Security & secrets', 5),
                     ('Running in production', 7), ('Interview practice', 11)],
        'learn': ['Build small, secure, reproducible Docker images', 'Explain how pods, deployments and services fit together',
                  'Tune probes, graceful shutdown and resource limits', 'Design ingress, network policies and service-to-service traffic',
                  'Manage secrets and harden clusters on AKS and EKS', 'Monitor, autoscale, upgrade and ship with GitOps',
                  'Debug real incidents under interview pressure', 'Compare AKS and EKS trade-offs with confidence'],
        'upcoming': [],
    },
    {
        'id': 'sd', 'dir': 'system-design', 'title': 'System Design', 'icon': '🏗️', 'abbr': 'S',
        'desc': 'Design large-scale systems the way senior and staff interviews expect: requirements and estimation, '
                'building blocks (load balancing, databases, replication, consistency, caching, queues, IDs, search, real-time), '
                'then full designs from URL shorteners to payments, chat, video and LLM systems. Simulators and model answers throughout.',
        'lessons': [
            ('06-system-design/interview-framework.html', '01-interview-framework.html', 'Framework, requirements & estimation'),
            ('05-microservices/scalability-fundamentals.html', '02-scalability-fundamentals.html', 'Scalability fundamentals'),
            ('06-system-design/edge-networking.html', '03-dns-lb-cdn-gateways.html', 'DNS, load balancers, CDN & gateways'),
            ('06-system-design/databases.html', '04-databases.html', 'Databases: SQL vs NoSQL, indexes, engines'),
            ('05-microservices/data-tier-scaling.html', '05-replication-sharding.html', 'Replication, sharding & consistent hashing'),
            ('06-system-design/consistency-consensus.html', '06-consistency-consensus.html', 'Consistency, CAP, quorums & consensus'),
            ('05-microservices/caching-at-scale.html', '07-caching.html', 'Caching at scale'),
            ('05-microservices/event-driven.html', '08-queues-streams.html', 'Queues, pub/sub & streams'),
            ('05-microservices/rate-limiting-multitenancy.html', '09-rate-limiting.html', 'Rate limiting & multi-tenancy'),
            ('05-microservices/resilience.html', '10-resilience.html', 'Resilience patterns'),
            ('06-system-design/ids-clocks.html', '11-ids-clocks-ordering.html', 'Unique IDs, clocks & ordering'),
            ('06-system-design/blob-storage.html', '12-blob-storage.html', 'Blob storage & large files'),
            ('06-system-design/search-indexing.html', '13-search-indexing.html', 'Search & indexing'),
            ('06-system-design/realtime.html', '14-realtime-communication.html', 'Real-time: WebSockets, SSE & presence'),
            ('06-system-design/url-shortener.html', '15-url-shortener.html', 'Design a URL shortener'),
            ('06-system-design/notification-system.html', '16-notification-system.html', 'Design a notification system'),
            ('06-system-design/news-feed.html', '17-news-feed.html', 'Design a news feed'),
            ('06-system-design/chat.html', '18-chat.html', 'Design a chat application'),
            ('06-system-design/proximity-ride-hailing.html', '19-proximity-ride-hailing.html', 'Proximity search & ride-hailing'),
            ('06-system-design/video-streaming.html', '20-video-streaming.html', 'Video streaming platform'),
            ('06-system-design/typeahead.html', '21-typeahead.html', 'Typeahead / autocomplete'),
            ('06-system-design/payment-system.html', '22-payment-system.html', 'Payment system'),
            ('06-system-design/web-crawler.html', '23-web-crawler.html', 'Web crawler'),
            ('06-system-design/collaborative-editing.html', '24-collaborative-editing.html', 'Collaborative editing'),
            ('06-system-design/metrics-alerting.html', '25-metrics-alerting.html', 'Metrics & alerting platform'),
            ('06-system-design/llm-rag-chat.html', '26-llm-rag-chat.html', 'LLM / RAG chat system'),
            ('06-system-design/multi-region-dr.html', '27-multi-region-dr.html', 'Multi-region active-active & DR'),
            ('06-system-design/failure-lessons.html', '28-failure-lessons.html', 'Lessons from failures & scenarios'),
        ],
        'chapters': [('Getting started', 1), ('Building blocks: traffic & data', 3), ('Building blocks: speed & reliability', 7),
                     ('Building blocks: data services', 11), ('Classic design problems', 15), ('Advanced design problems', 20)],
        'learn': ['Run a system design interview with a clear framework', 'Estimate traffic, storage and bandwidth quickly',
                  'Choose databases, caches, queues and storage with reasons', 'Reason about replication, sharding, consistency and consensus',
                  'Design for failure: rate limits, retries, circuit breakers', 'Walk through 14 complete designs end to end',
                  'Map every design to Azure and AWS services', 'Answer the follow-up questions interviewers actually ask'],
        'upcoming': [],
    },
    {
        'id': 'ms', 'dir': 'microservices', 'title': 'Microservices', 'icon': '🧩', 'abbr': 'M',
        'desc': 'Build and run microservices that survive production: drawing service boundaries with DDD, sync and async '
                'communication, sagas and the outbox, scaling the data tier, caching, autoscaling, rate limiting, resilience '
                'patterns, observability and a hands-on incident playbook. .NET, Azure and AWS examples with simulators throughout.',
        'lessons': [
            ('05-microservices/service-boundaries.html', '01-service-boundaries.html', 'Service boundaries: DDD & strangler fig'),
            ('05-microservices/scalability-fundamentals.html', '02-scalability-fundamentals.html', 'Scalability fundamentals'),
            ('05-microservices/service-communication.html', '03-service-communication.html', 'Service communication: REST, gRPC, messaging'),
            ('05-microservices/event-driven.html', '04-event-driven.html', 'Async & event-driven architecture'),
            ('05-microservices/saga-outbox.html', '05-saga-outbox.html', 'Saga & outbox: consistency across services'),
            ('05-microservices/data-tier-scaling.html', '06-data-tier-scaling.html', 'Scaling the data tier'),
            ('05-microservices/caching-at-scale.html', '07-caching-at-scale.html', 'Caching at scale'),
            ('05-microservices/autoscaling-aks.html', '08-autoscaling-aks.html', 'Autoscaling on AKS: HPA, KEDA, nodes'),
            ('05-microservices/rate-limiting-multitenancy.html', '09-rate-limiting-multitenancy.html', 'Rate limiting & noisy neighbours'),
            ('05-microservices/resilience.html', '10-resilience.html', 'Resilience: retries, timeouts, breakers'),
            ('05-microservices/observability.html', '11-observability.html', 'Observability: logs, metrics, traces'),
            ('05-microservices/incident-playbook.html', '12-incident-playbook.html', 'Production incident playbook'),
        ],
        'chapters': [('Foundations', 1), ('Communication & consistency', 3), ('Scaling', 6), ('Reliability & operations', 10)],
        'learn': ['Draw service boundaries with DDD and avoid the distributed monolith', 'Choose REST, gRPC or messaging per interaction',
                  'Keep data consistent with sagas, the outbox and idempotency', 'Scale databases, caches and pods under real load',
                  'Protect services with rate limits, timeouts, retries and breakers', 'Instrument services with OpenTelemetry logs, metrics and traces',
                  'Run an incident from alert to postmortem', 'Explain each pattern on Azure and AWS'],
        'upcoming': [],
    },
    {
        'id': 'cloud', 'dir': 'cloud', 'title': 'Azure & AWS Cloud', 'icon': '☁️', 'abbr': 'C',
        'desc': 'Cloud architecture for .NET engineers on Azure, mapped to AWS at every step: identity and RBAC, networking and '
                'private endpoints, choosing compute, storage and databases, messaging, API Management, serverless, secrets, '
                'monitoring with KQL, AKS operations, deployments, multi-region DR, landing zones, IaC and cost. Simulators in every lesson.',
        'lessons': [
            ('04-azure-cloud/identity-governance.html', '01-identity-governance.html', 'Identity, RBAC & governance'),
            ('04-azure-cloud/networking.html', '02-networking.html', 'Networking & private endpoints'),
            ('04-azure-cloud/compute-choices.html', '03-compute-choices.html', 'Choosing compute'),
            ('04-azure-cloud/storage.html', '04-storage.html', 'Storage: tiers & redundancy'),
            ('04-azure-cloud/databases.html', '05-databases.html', 'Azure SQL vs Cosmos DB'),
            ('04-azure-cloud/messaging-choices.html', '06-messaging-choices.html', 'Service Bus vs Event Grid vs Event Hubs'),
            ('04-azure-cloud/servicebus-deep-dive.html', '07-servicebus-deep-dive.html', 'Service Bus in depth'),
            ('04-azure-cloud/eventhub-consumer.html', '08-eventhub-consumer.html', 'Event Hubs consumers on AKS'),
            ('04-azure-cloud/api-management.html', '09-api-management.html', 'API Management'),
            ('04-azure-cloud/functions-serverless.html', '10-functions-serverless.html', 'Functions & serverless'),
            ('04-azure-cloud/keyvault-secrets.html', '11-keyvault-secrets.html', 'Key Vault & secrets'),
            ('04-azure-cloud/monitoring-kql.html', '12-monitoring-kql.html', 'Monitoring & KQL'),
            ('04-azure-cloud/aks-troubleshooting.html', '13-aks-troubleshooting.html', 'AKS production troubleshooting'),
            ('04-azure-cloud/zero-downtime-deployments.html', '14-zero-downtime-deployments.html', 'Zero-downtime deployments'),
            ('04-azure-cloud/well-architected-dr.html', '15-well-architected-dr.html', 'Well-Architected & multi-region DR'),
            ('04-azure-cloud/landing-zones-iac.html', '16-landing-zones-iac.html', 'Landing zones & IaC'),
            ('04-azure-cloud/cost-optimization.html', '17-cost-optimization.html', 'Cost optimization & FinOps'),
            ('04-azure-cloud/cloud-scenarios.html', '18-cloud-scenarios.html', 'Cloud scenarios & AWS mapping'),
        ],
        'chapters': [('Foundations', 1), ('Data', 4), ('Messaging & integration', 6), ('Operations', 11), ('Architecture', 15), ('Interview practice', 18)],
        'learn': ['Design identity with Entra ID, RBAC, managed identities and policies (and AWS IAM)', 'Build private networks: VNets, NSGs, private endpoints and DNS',
                  'Pick the right compute: App Service, Functions, Container Apps, AKS, Lambda, ECS', 'Choose storage tiers, redundancy and databases by access pattern and cost',
                  'Use Service Bus, Event Grid and Event Hubs correctly', 'Secure, observe and deploy services without downtime',
                  'Design multi-region, governed, cost-efficient landing zones', 'Translate every design between Azure and AWS'],
        'upcoming': [],
    },
    {
        'id': 'data', 'dir': 'data', 'title': 'Data Engineering', 'icon': '📊', 'abbr': 'D',
        'desc': 'Data engineering for senior interviews: file formats, SQL and data modelling, Spark internals and tuning, '
                'Structured Streaming, Delta Lake, Databricks, Iceberg and Dremio, orchestration, CDC, data quality and lakehouse '
                'architecture on Azure and AWS. Simulators in every lesson.',
        'lessons': [
            ('13-data-engineering/fundamentals-formats.html', '01-fundamentals-formats.html', 'Fundamentals & file formats'),
            ('13-data-engineering/sql-for-data.html', '02-sql-for-data.html', 'SQL for data engineers'),
            ('13-data-engineering/data-modeling-scd.html', '03-data-modeling-scd.html', 'Data modelling & SCD'),
            ('10-pyspark/spark-architecture.html', '04-spark-architecture.html', 'Spark architecture'),
            ('10-pyspark/dataframes-joins.html', '05-dataframes-joins.html', 'DataFrames & joins'),
            ('10-pyspark/partitioning-skew-aqe.html', '06-partitioning-skew-aqe.html', 'Partitioning, skew & AQE'),
            ('10-pyspark/performance-tuning.html', '07-performance-tuning.html', 'Performance tuning & the Spark UI'),
            ('10-pyspark/structured-streaming.html', '08-structured-streaming.html', 'Structured Streaming'),
            ('11-databricks/delta-lake-internals.html', '09-delta-lake-internals.html', 'Delta Lake internals'),
            ('11-databricks/databricks-platform.html', '10-databricks-platform.html', 'Databricks platform'),
            ('12-dremio-iceberg/iceberg-internals.html', '11-iceberg-internals.html', 'Iceberg internals'),
            ('12-dremio-iceberg/dremio-semantic-layer.html', '12-dremio-semantic-layer.html', 'Dremio & the semantic layer'),
            ('13-data-engineering/orchestration-backfills.html', '13-orchestration-backfills.html', 'Orchestration & backfills'),
            ('13-data-engineering/cdc-incremental.html', '14-cdc-incremental.html', 'CDC & incremental loads'),
            ('13-data-engineering/data-quality-governance.html', '15-data-quality-governance.html', 'Data quality & governance'),
            ('13-data-engineering/lakehouse-architecture.html', '16-lakehouse-architecture.html', 'Lakehouse architecture on Azure & AWS'),
            ('10-pyspark/coding-patterns.html', '17-coding-patterns.html', 'PySpark coding patterns'),
            ('13-data-engineering/data-engineering-scenarios.html', '18-data-engineering-scenarios.html', 'Data engineering scenarios'),
        ],
        'chapters': [('Foundations', 1), ('Spark', 4), ('Lakehouse', 9), ('Pipelines', 13), ('Architecture', 16), ('Interview practice', 17)],
        'learn': ['Choose file formats, layouts and compression for analytics', 'Write window functions, joins and CTEs confidently',
                  'Model facts, dimensions and SCD Type 2 with MERGE', 'Explain Spark jobs, stages, tasks, shuffles and the physical plan',
                  'Fix skew, small files and slow joins with AQE and partitioning', 'Run Delta Lake and Iceberg tables: MERGE, time travel, compaction',
                  'Build reliable incremental pipelines: CDC, backfills, orchestration, data quality', 'Design lakehouse platforms on Azure and AWS'],
        'upcoming': [],
    },
    {
        'id': 'ai', 'dir': 'ai', 'title': 'AI Engineering', 'icon': '🤖', 'abbr': 'AI',
        'desc': 'Build production AI applications: how LLMs work, ML fundamentals, prompting and structured output, embeddings '
                'and vector search, RAG, tool calling and agents, evaluation, guardrails and security, cost and latency, LLMOps, '
                'Azure AI Foundry and AWS Bedrock, fine-tuning and self-hosting. Simulators in every lesson.',
        'lessons': [
            ('14-ai-ml/llm-fundamentals.html', '01-llm-fundamentals.html', 'How LLMs work'),
            ('14-ai-ml/ml-fundamentals.html', '02-ml-fundamentals.html', 'ML fundamentals for AI engineers'),
            ('14-ai-ml/prompt-engineering.html', '03-prompt-engineering.html', 'Prompt engineering & structured output'),
            ('14-ai-ml/embeddings-vector-search.html', '04-embeddings-vector-search.html', 'Embeddings & vector search'),
            ('14-ai-ml/rag-pipeline-chunking.html', '05-rag-pipeline-chunking.html', 'RAG pipeline & chunking'),
            ('14-ai-ml/hybrid-search-reranking.html', '06-hybrid-search-reranking.html', 'Hybrid search & reranking'),
            ('14-ai-ml/advanced-rag.html', '07-advanced-rag.html', 'Advanced RAG patterns'),
            ('14-ai-ml/tool-calling.html', '08-tool-calling.html', 'Tool calling & structured actions'),
            ('14-ai-ml/agents-orchestration.html', '09-agents-orchestration.html', 'AI agents & orchestration'),
            ('14-ai-ml/agent-frameworks-mcp.html', '10-agent-frameworks-mcp.html', 'Agent frameworks & MCP'),
            ('14-ai-ml/evaluating-llm-apps.html', '11-evaluating-llm-apps.html', 'Evaluating LLM applications'),
            ('14-ai-ml/guardrails-ai-security.html', '12-guardrails-ai-security.html', 'Guardrails & AI security'),
            ('14-ai-ml/cost-latency.html', '13-cost-latency.html', 'Cost & latency optimization'),
            ('14-ai-ml/llmops-observability.html', '14-llmops-observability.html', 'LLMOps & observability'),
            ('14-ai-ml/azure-foundry-aws-bedrock.html', '15-azure-foundry-aws-bedrock.html', 'Azure AI Foundry & AWS Bedrock'),
        ],
        'chapters': [('Foundations', 1), ('RAG', 5), ('Agents', 8), ('Production', 11)],
        'learn': ['Explain tokens, attention, context windows, KV cache and sampling', 'Pick the right metric and threshold for a model',
                  'Write prompts that pass a test set and return valid JSON every time', 'Choose embeddings, similarity metrics and ANN indexes',
                  'Build RAG with hybrid search, reranking and citations', 'Design tool-calling agents that are safe and debuggable',
                  'Evaluate, secure, monitor and cost-optimize LLM applications', 'Choose between prompting, RAG, fine-tuning and self-hosting'],
        'upcoming': ['Fine-tuning vs RAG vs prompting',
                     'Self-hosting & inference', 'MLOps: MLflow, registry & drift', 'AI system design', 'AI engineering scenarios'],
    },
]

HEAD_SCRIPT = ("<script>(function(){var d=document.documentElement,s;try{s=window.localStorage;"
               "var t=s.getItem('ip-theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');"
               "d.setAttribute('data-theme',t);if(s.getItem('ip-layout')!=='right')d.setAttribute('data-layout','split');"
               "if(s.getItem('ip-topics-collapsed')==='1')d.classList.add('topics-collapsed');"
               "if(s.getItem('ip-toc-collapsed')==='1')d.classList.add('toc-collapsed');}"
               "catch(e){d.setAttribute('data-theme','light');}})();</script>")

PLANNED = {}   # course id → lessons planned, for courses still being written (shows 'n / planned')
ICONS = {'08-autoscaling.html': '↕️', '05-replication-sharding.html': '🧩'}   # override where two source pages share an emoji
SYMBOLS = re.compile(r'[▶🗺🧭]')


def read(p):
    with open(os.path.join(ROOT, p), encoding='utf-8') as f:
        return f.read()


def write(p, s):
    full = os.path.join(OUT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)


def clean(fragment):
    """HTML fragment → plain text for titles and the index."""
    t = html.unescape(re.sub(r'<[^>]+>', '', fragment))
    t = SYMBOLS.sub('', t)
    t = re.sub(r'^\s*\d+\.\s*', '', t)
    return re.sub(r'\s+', ' ', t).strip()


def topbar(root, crumb_html, with_panels):
    panel_btns = ('<button class="tb-btn" data-panel="topics" title="Course topics">📚<span class="lbl">Topics</span></button>'
                  '<button class="tb-btn" data-panel="toc" title="On this page">☰<span class="lbl">On this page</span></button>'
                  '<button class="tb-btn only-desktop" id="sx-btn-layout" title="Move the topics panel left / right">⇄</button>') if with_panels else ''
    return ('<div class="topbar" role="banner">'
            '<a class="brand" href="' + root + 'index.html"><span class="logo">⎈</span><span class="bt">Engineering Notes</span></a>'
            + crumb_html +
            '<div class="search"><input id="sx-q" type="search" placeholder="Search lessons and questions  ( / )" autocomplete="off" aria-label="Search">'
            '<div class="results" id="sx-res"></div></div>'
            '<div class="tb-actions"><button class="tb-btn only-small" id="sx-btn-search" title="Search">🔍</button>'
            + panel_btns +
            '<button class="tb-btn" id="sx-btn-theme" title="Light / dark"></button></div></div>')


def head(title, extra_css=''):
    return ('<!doctype html>\n<html lang="en" data-theme="light">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            '<title>' + html.escape(title) + '</title>\n' + HEAD_SCRIPT + '\n')


# every source page that is a lesson in some course → (course dir, output file)
GLOBAL = {}
for _c in COURSES:
    for _src, _new, _ in _c['lessons']:
        GLOBAL.setdefault(_src, []).append((_c['dir'], _new))
PRIMARY = {src: refs[0][0] for src, refs in GLOBAL.items()}   # course that owns a shared page in search and the index


def make_rewriter(src_dir, course_dir):
    """Rewrite .html links in content and scripts so they work from site/<course_dir>/.
    Links to lessons of any course go to the site version; other pages go to the original deep dive."""
    def resolve(tok):
        path, _, frag = tok.partition('#')
        rp = posixpath.normpath(posixpath.join(src_dir, path))
        if rp in GLOBAL:
            refs = GLOBAL[rp]
            d, f = next((r for r in refs if r[0] == course_dir), refs[0])
            new = f if d == course_dir else '../' + d + '/' + f
        elif rp == 'index.html' or rp.endswith('/index.html') and rp.startswith('17-kubernetes-docker'):
            new = '../index.html'
        else:
            new = '../../' + rp
        return new + ('#' + frag if frag else '')

    def rw(text):
        text = re.sub(r'href="([^"#:]+?\.html(?:#[^"]*)?)"', lambda m: 'href="' + resolve(m.group(1)) + '"', text)
        text = re.sub(r"'([\w./-]+?\.html(?:#[\w-]+)?)'", lambda m: "'" + resolve(m.group(1)) + "'", text)
        return text
    return rw


def extract(src):
    s = read(src)
    css = re.search(r'<style>(.*?)</style>', s, re.S).group(1)
    css = re.sub(r'@media \(prefers-color-scheme: dark\) \{ :root \{([^}]*)\} \}', r'html[data-theme="dark"] {\1}', css)
    h1 = re.search(r'<h1>(.*?)</h1>', s, re.S).group(1).strip()
    m = re.match(r'(\S+)\s+(.*)', h1, re.S)
    icon, h1t = (m.group(1), m.group(2)) if m and not m.group(1)[0].isascii() else ('📘', h1)
    sub = re.search(r'</h1>\s*<p>(.*?)</p>', s, re.S).group(1).strip()
    sub = re.sub(r'^Part \d+.*? series\.\s*', '', sub)
    sub = sub[0].upper() + sub[1:] if sub else sub
    content = re.search(r'</nav>\s*<div>(.*)</div>\s*</div>\s*</main>', s, re.S).group(1)
    scripts = s[s.index('</main>') + len('</main>'): s.rindex('</body>')]
    scripts = scripts.replace('<script src="../deep.js"></script>', '<script src="../../deep.js"></script>')
    return dict(css=css, icon=icon, h1=h1t, sub=sub, content=content, scripts=scripts)


def index_content(content):
    """Give every Q&A <details> an id; collect (id, title) for sections and questions."""
    sections, qs, n = [], [], [0]
    spans = [(m.start(), m.group(1), m.group(2)) for m in re.finditer(r'<section id="([^"]+)">\s*<h2>(.*?)</h2>', content, re.S)]
    for i, (pos, sid, h2) in enumerate(spans):
        sections.append([sid, clean(h2)])

    def tag(m):
        n[0] += 1
        return '<details id="q' + str(n[0]) + '"><summary>'
    content = re.sub(r'<details><summary>', tag, content)
    for m in re.finditer(r'<details id="(q\d+)"><summary>(.*?)</summary>', content, re.S):
        qs.append([m.group(1), clean(m.group(2))])
    return content, sections, qs


def chapter_of(c, n):
    """Index of the chapter that lesson number n belongs to."""
    idx = 0
    for i, (_, start) in enumerate(c['chapters']):
        if n >= start:
            idx = i
    return idx


def build():
    data = {'courses': []}
    for c in COURSES:
        lessons = []
        for i, (src, new, short_t) in enumerate(c['lessons']):
            e = extract(src)
            rw = make_rewriter(posixpath.dirname(src), c['dir'])
            content, sections, qs = index_content(rw(e['content']))
            words = len(re.sub(r'<[^>]+>', ' ', content).split())
            sims = len(re.findall(r'<h2>[^<]*▶', content))
            lessons.append(dict(n=int(new[:2]), file=new, title=short_t, icon=ICONS.get(new, e['icon']), h1=e['h1'], sub=e['sub'],
                                mins=max(3, round(words / 200)), sims=sims, dup=PRIMARY[src] != c['dir'], ch=chapter_of(c, int(new[:2])), sections=sections, qs=qs,
                                _css=e['css'], _content=content, _scripts=rw(e['scripts'])))
        for i, l in enumerate(lessons):
            prev = lessons[i - 1] if i else None
            nxt = lessons[i + 1] if i + 1 < len(lessons) else None
            write(c['dir'] + '/' + l['file'], lesson_page(c, l, prev, nxt, len(lessons)))
        cd = {'id': c['id'], 'dir': c['dir'], 'title': c['title'], 'icon': c['icon'],
              'chapters': [t for t, _ in c['chapters']], 'upcoming': c.get('upcoming', []),
              'lessons': [{k: v for k, v in l.items() if not k.startswith('_')} for l in lessons]}
        data['courses'].append(cd)
        write(c['dir'] + '/index.html', course_page(c, cd))
    write('assets/search-index.js', '/* generated by build_site.py */\nwindow.SITE_DATA = ' + json.dumps(data, ensure_ascii=False) + ';\n')
    write('index.html', home_page(data))
    print('built', sum(len(c['lessons']) for c in data['courses']), 'lessons into', OUT)


def lesson_page(c, l, prev, nxt, total):
    chapter = c['chapters'][l['ch']][0]
    crumb = ('<span class="crumb">/ <a href="index.html">' + html.escape(c['title']) + '</a> / '
             '<span class="crumb-ch">' + html.escape(chapter) + ' /</span> Lesson ' + str(l['n']) + '</span>')
    pager = '<nav class="pager" id="sx-pager">'
    if prev:
        pager += '<a class="prev" href="' + prev['file'] + '"><small>← Previous lesson</small><b>' + prev['icon'] + ' ' + html.escape(prev['title']) + '</b></a>'
    if nxt:
        pager += '<a class="next" href="' + nxt['file'] + '"><small>Next lesson →</small><b>' + nxt['icon'] + ' ' + html.escape(nxt['title']) + '</b></a>'
    else:
        pager += '<a class="next" href="index.html"><small>Course finished →</small><b>' + c['icon'] + ' Back to the course page</b></a>'
    pager += '</nav>'
    bottom = ('<div class="lesson-bar">'
              + ('<a class="lb-btn" href="' + prev['file'] + '" title="' + html.escape(prev['title']) + '">← <span>Back</span></a>' if prev
                 else '<a class="lb-btn" href="index.html">← <span>Course</span></a>') +
              '<span class="lb-mid"><span class="lb-pos">Lesson ' + str(l['n']) + ' of ' + str(total) + '</span>'
              '<button class="btn-done sx-done">Mark as complete</button></span>'
              + ('<a class="lb-btn primary" href="' + nxt['file'] + '" title="' + html.escape(nxt['title']) + '"><span>Next</span> →</a>' if nxt
                 else '<a class="lb-btn primary" href="index.html"><span>Finish</span> ✓</a>') +
              '</div>')
    panel = lambda pid, label, title, body: (
        '<aside class="panel" id="' + pid + '" aria-label="' + label + '"><div class="panel-head"><b>' + title + '</b>'
        '<button data-panel="' + ('topics' if pid == 'sx-topics' else 'toc') + '" title="Collapse / close">⇥</button></div>'
        '<button class="rail" data-panel="' + ('topics' if pid == 'sx-topics' else 'toc') + '" title="Expand">' + label + '</button>'
        '<div class="panel-body">' + body + '</div></aside>')
    return (head(l['h1'] + ' · ' + c['title']) +
            '<link rel="stylesheet" href="../../style.css">\n<link rel="stylesheet" href="../../deep.css">\n'
            '<link rel="stylesheet" href="../assets/site.css">\n<style>' + l['_css'] + '</style>\n</head>\n'
            '<body data-root="../" data-course="' + c['id'] + '" data-lesson="' + l['file'] + '">\n' +
            topbar('../', crumb, True) + '\n<div class="readbar"><i id="sx-read"></i></div>\n<div class="shell">\n'
            '<main id="sx-content"><div class="content-inner">\n'
            '<div class="lesson-head"><div class="eyebrow">' + html.escape(chapter) + ' · Lesson ' + str(l['n']) + ' of ' + str(total) + '</div>'
            '<h1>' + l['icon'] + ' ' + l['h1'] + '</h1><p class="sub">' + l['sub'] + '</p>'
            '<div class="lh-row"><span class="chip">⏱ ' + str(l['mins']) + ' min read</span><span class="chip">📑 ' + str(len(l['sections'])) + ' sections</span>'
            + ('<span class="chip">▶ ' + str(l['sims']) + ' interactive</span>' if l['sims'] else '')
            + ('<span class="chip">💬 ' + str(len(l['qs'])) + ' interview questions</span>' if l['qs'] else '') +
            '</div></div>\n' +
            l['_content'] + pager +
            '\n</div>' + bottom + '</main>\n' +
            panel('sx-topics', 'Course', html.escape(c['title']), '<div id="sx-outline"></div>') +
            panel('sx-toc', 'On this page', 'On this page', '<div class="toc-time">⏱ ' + str(l['mins']) + ' min read</div><div class="toc-list" id="sx-toclist"></div>') +
            '\n</div>\n<div class="backdrop" id="sx-backdrop"></div>\n' +
            l['_scripts'] +
            '<script src="../assets/search-index.js"></script>\n<script src="../assets/site.js"></script>\n</body>\n</html>\n')


def course_stats(cd):
    mins = sum(l['mins'] for l in cd['lessons'])
    return dict(lessons=len(cd['lessons']), hours=max(1, round(mins / 60)), qs=sum(len(l['qs']) for l in cd['lessons']),
                sims=sum(l['sims'] for l in cd['lessons']), chapters=len({l['ch'] for l in cd['lessons']}))


def course_page(c, cd):
    st = course_stats(cd)
    chapters = []
    for ci, title in enumerate(cd['chapters']):
        ls = [l for l in cd['lessons'] if l['ch'] == ci]
        if not ls:
            continue   # chapter not built yet; listed under 'coming soon'
        mins = sum(l['mins'] for l in ls)
        rows = ''.join(
            '<li><a href="' + l['file'] + '" data-k="' + cd['id'] + '/' + l['file'] + '">'
            '<span class="st" aria-hidden="true"></span><span class="li-ic">' + l['icon'] + '</span>'
            '<span class="li-t"><b>' + html.escape(l['title']) + '</b><small>' + short(l['sub'], 150) + '</small></span>'
            '<span class="li-m">' + ('▶ ' + str(l['sims']) + ' · ' if l['sims'] else '') + str(l['mins']) + ' min</span></a></li>' for l in ls)
        chapters.append('<details class="chap" data-ch="' + str(ci) + '"' + (' open' if ci == 0 else '') + '><summary>'
                        '<span class="ch-n">' + str(ci + 1) + '</span><span class="ch-t"><b>' + html.escape(title) + '</b>'
                        '<small>' + str(len(ls)) + ' lesson' + ('s' if len(ls) != 1 else '') + ' · ' + str(mins) + ' min</small></span>'
                        '<span class="ch-p" data-chp="' + cd['id'] + ':' + str(ci) + '"></span><span class="ch-x">▾</span></summary>'
                        '<ol class="chap-list">' + rows + '</ol></details>')
    if cd['upcoming']:
        chapters.append('<details class="chap soon"><summary><span class="ch-n">+</span><span class="ch-t"><b>Coming soon</b>'
                        '<small>' + str(len(cd['upcoming'])) + ' lessons in progress</small></span><span class="ch-x">▾</span></summary>'
                        '<ol class="chap-list">' + ''.join('<li><span class="soon-row"><span class="st"></span><span class="li-t"><b>'
                                                           + html.escape(t) + '</b></span><span class="li-m">soon</span></span></li>' for t in cd['upcoming']) + '</ol></details>')
    learn = ''.join('<li>' + html.escape(x) + '</li>' for x in c.get('learn', []))
    side = ('<aside class="cp-card"><div class="cp-ic">' + cd['icon'] + '</div>'
            '<div data-course-progress="' + cd['id'] + '"></div>'
            '<a class="cta" data-course-cta="' + cd['id'] + '" href="' + cd['lessons'][0]['file'] + '">Start learning →</a>'
            '<ul class="cp-inc"><li>📚 ' + str(st['lessons']) + ' lessons in ' + str(st['chapters']) + ' chapters</li>'
            '<li>⏱ About ' + str(st['hours']) + ' hours of reading</li>'
            '<li>▶ ' + str(st['sims']) + ' interactive simulators</li>'
            '<li>💬 ' + str(st['qs']) + ' interview questions with answers</li>'
            '<li>☁️ Azure and AWS mappings</li><li>💾 Progress saved in this browser</li></ul></aside>')
    crumb = '<span class="crumb">/ ' + html.escape(c['title']) + '</span>'
    return (head(c['title'] + ' · Engineering Notes') +
            '<link rel="stylesheet" href="../../style.css">\n<link rel="stylesheet" href="../../deep.css">\n<link rel="stylesheet" href="../assets/site.css">\n'
            '<style>:root{--c:#326ce5;--c-soft:#dbeafe}html[data-theme="dark"]{--c-soft:#172554}</style>\n</head>\n'
            '<body data-root="../" data-course-page="' + cd['id'] + '">\n' + topbar('../', crumb, False) +
            '\n<div class="cp-hero"><div class="cp-wrap"><div class="cp-eyebrow"><a href="../index.html">All courses</a> / Course</div>'
            '<h1>' + cd['icon'] + ' ' + html.escape(c['title']) + '</h1><p>' + html.escape(c['desc']) + '</p>'
            '<div class="cp-stats"><span><b>' + str(st['lessons']) + '</b> lessons</span><span><b>' + str(st['hours']) + ' h</b> reading</span>'
            '<span><b>' + str(st['sims']) + '</b> simulators</span><span><b>' + str(st['qs']) + '</b> interview Q&amp;A</span></div></div></div>\n'
            '<div class="cp-wrap cp-grid"><div class="cp-main">'
            + ('<h2>What you will learn</h2><ul class="learn">' + learn + '</ul>' if learn else '') +
            '<div class="cc-head"><h2>Course content</h2><button class="link-btn" id="sx-expand">Expand all</button></div>'
            '<p class="muted cc-sub">' + str(st['chapters']) + ' chapters · ' + str(st['lessons']) + ' lessons · about ' + str(st['hours']) + ' hours</p>'
            + ''.join(chapters) +
            '</div>' + side + '</div>\n'
            '<footer class="muted cp-wrap" style="padding:30px 24px 60px">Built from the deep-dive lessons · progress is saved in this browser</footer>\n'
            '<script src="../assets/search-index.js"></script>\n<script src="../assets/site.js"></script>\n</body>\n</html>\n')


def home_page(data):
    cards = []
    for c in data['courses']:
        st = course_stats(c)
        src = next(x for x in COURSES if x['id'] == c['id'])
        cards.append(
            '<a class="cat-card" href="' + c['dir'] + '/index.html"><div class="cat-top"><span class="cat-ic">' + c['icon'] + '</span>'
            '<span class="cat-badge">' + str(st['lessons']) + (' / ' + str(PLANNED[c['id']]) if c['id'] in PLANNED else '') + ' lessons</span></div>'
            '<h3>' + html.escape(c['title']) + '</h3><p>' + short(src['desc'], 170) + '</p>'
            '<div class="cat-meta"><span>⏱ ' + str(st['hours']) + ' h</span><span>▶ ' + str(st['sims']) + ' simulators</span><span>💬 ' + str(st['qs']) + ' Q&amp;A</span></div>'
            '<div data-course-progress="' + c['id'] + '"></div><span class="cat-go">View course →</span></a>')

    # A–Z index of section topics: identical titles across lessons merge into one entry with lesson chips
    topics = {}
    for c in data['courses']:
        for l in c['lessons']:
            for sid, t in l['sections']:
                if not l['dup']:
                    topics.setdefault(t, []).append((c, l, sid))
    groups = {}
    for t in sorted(topics, key=lambda x: x.casefold()):
        letter = t[0].upper() if t[0].isalpha() else '#'
        groups.setdefault(letter, []).append(t)
    letters = sorted(groups, key=lambda x: (x != '#', x))

    def entry(t):
        refs = topics[t]
        if len(refs) == 1:
            c, l, sid = refs[0]
            return ('<li><a href="' + c['dir'] + '/' + l['file'] + '#' + sid + '">' + html.escape(t) + '</a>'
                    ' <span class="muted">· ' + html.escape(l['title']) + '</span></li>')
        return ('<li>' + html.escape(t) + '<span class="ls">' + ''.join(
            '<a href="' + c['dir'] + '/' + l['file'] + '#' + sid + '" title="' + html.escape(c['title'] + ': ' + l['title']) + '">'
            + next(x['abbr'] for x in COURSES if x['id'] == c['id']) + str(l['n']) + '</a>'
            for c, l, sid in refs) + '</span></li>')
    az = ('<div class="letters">' + ''.join('<a href="#az-' + ('num' if g == '#' else g) + '">' + g + '</a>' for g in letters) + '</div>'
          '<div class="az">' + ''.join('<div class="grp" id="az-' + ('num' if g == '#' else g) + '"><h4>' + g + '</h4><ul>' +
                                      ''.join(entry(t) for t in groups[g]) + '</ul></div>' for g in letters) + '</div>')
    qs = ''.join(
        '<details class="qgrp"><summary>' + l['icon'] + ' ' + html.escape(c['title']) + ' · Lesson ' + str(l['n']) + ': ' + html.escape(l['title']) + ' <span class="muted">(' + str(len(l['qs'])) + ')</span></summary><ul>' +
        ''.join('<li><a href="' + c['dir'] + '/' + l['file'] + '#' + qid + '">' + html.escape(q) + '</a></li>' for qid, q in l['qs']) + '</ul></details>'
        for c in data['courses'] for l in c['lessons'] if l['qs'] and not l['dup'])
    uniq = [l for c in data['courses'] for l in c['lessons'] if not l['dup']]   # shared lessons counted once
    total = dict(lessons=len(uniq), sims=sum(l['sims'] for l in uniq), qs=sum(len(l['qs']) for l in uniq))

    return (head('Engineering Notes · Courses') +
            '<link rel="stylesheet" href="../style.css">\n<link rel="stylesheet" href="../deep.css">\n<link rel="stylesheet" href="assets/site.css">\n'
            '<style>:root{--c:#326ce5;--c-soft:#dbeafe}html[data-theme="dark"]{--c-soft:#172554}</style>\n</head>\n<body data-root="./">\n' +
            topbar('', '<span class="crumb">/ All courses</span>', False) +
            '\n<div class="cp-hero home-hero"><div class="cp-wrap"><h1>Learn it, try it, explain it.</h1>'
            '<p>Interview-ready courses for senior engineers: text-first lessons, interactive simulators and model answers.</p>'
            '<div class="cp-stats"><span><b>' + str(len(data['courses'])) + '</b> courses</span><span><b>' + str(total['lessons']) + '</b> lessons</span>'
            '<span><b>' + str(total['sims']) + '</b> simulators</span><span><b>' + str(total['qs']) + '</b> interview Q&amp;A</span></div></div></div>\n'
            '<div class="home">\n<div id="sx-continue"></div>\n<h2>Courses</h2><div class="cat-grid">' + ''.join(cards) + '</div>\n'
            '<h2 id="index">🔎 Index</h2><div class="idx-tools"><input id="sx-filter" type="search" placeholder="Filter topics and questions…" aria-label="Filter index"></div>'
            '<h3>Topics A–Z</h3>' + az +
            '<h3 style="margin-top:34px">Interview questions by lesson</h3>' + qs +
            '\n<footer class="muted">Built from the deep-dive lessons · progress is saved in this browser</footer>\n</div>\n'
            '<script src="assets/search-index.js"></script>\n<script src="assets/site.js"></script>\n</body>\n</html>\n')


def short(sub, n=190):
    t = clean(sub)
    return html.escape(t if len(t) <= n else t[:n].rsplit(' ', 1)[0] + '…')


if __name__ == '__main__':
    build()
