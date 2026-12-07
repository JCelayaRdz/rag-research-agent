# Research Assistant

>  **Work in progress.** This project is being built step by step; most of what is described below is planned, not implemented yet. Progress is tracked in the [issues](https://github.com/JCelayaRdz/rag-research-agent/issues).

An AI research assistant that combines **paper discovery** with a **personal knowledge base**:

1. **Ask a research question** in natural language.
2. **Get an answer backed by papers**: the assistant searches academic sources (Semantic Scholar, ArXiv) and synthesizes what the papers say, citing each one and showing where studies agree or disagree.
3. **Save the papers you care about** to a project: their full text is downloaded and indexed.
4. **Go deeper** by chatting with the full text of your saved papers, with every answer citing the exact passage it comes from.

## Architecture

```mermaid
graph TB
    User(["User (browser)"])

    subgraph Edge["Edge"]
        CF["CloudFront + S3<br/>React SPA"]
        ALB["Application Load Balancer"]
    end

    subgraph ECS["AWS ECS Fargate"]
        MainAPI["Main API<br/>Auth · Projects · Documents<br/>Conversations · Indexing"]
        AgentService["Agent Service<br/>LangGraph · Paper discovery<br/>RAG · Streaming"]
        MCPServer["MCP Server<br/>search_papers · index_document"]
    end

    subgraph Data["Data"]
        PG[("PostgreSQL + pgvector")]
        S3[("S3<br/>Original PDFs")]
    end

    subgraph External["External services"]
        Papers["Semantic Scholar · ArXiv"]
        LLM["LLM provider"]
        Langfuse["Langfuse<br/>Tracing"]
    end

    User --> CF
    User -->|"HTTPS + JWT"| ALB --> MainAPI
    MainAPI --> AgentService
    MainAPI --> PG
    MainAPI --> S3
    MainAPI -->|"Open-access PDFs"| Papers
    AgentService -->|"MCP"| MCPServer
    AgentService --> PG
    AgentService --> LLM
    AgentService -.-> Langfuse
    MCPServer -->|"Search"| Papers
    MCPServer -->|"Trigger indexing"| MainAPI
```

## Tech stack

- **Backend:** Python, FastAPI, psycopg 3 (async, raw SQL), Alembic
- **AI:** LangGraph, RAG with pgvector, MCP, Langfuse for tracing
- **Frontend:** React, TypeScript, Vite, Tailwind, shadcn/ui
- **Infrastructure:** Docker, AWS (ECS Fargate, RDS, S3, CloudFront), Terraform, GitHub Actions

## License

[CC BY-NC 4.0](LICENSE)
