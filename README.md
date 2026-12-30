# \# WearQuery AI

# 

# \*\*Conversational Fashion Discovery \& Constraint-Aware Recommendation Engine\*\*

# 

# WearQuery AI is an AI-powered product discovery system

# that combines natural-language understanding, structured

# search planning, hybrid retrieval, cross-encoder reranking,

# and conversational refinement.

# 

# Built as a portfolio engineering project, it focuses on

# reliable recommendations grounded in catalogue records

# rather than LLM-generated product information.

# 

# \## Problem Statement

# 

# Traditional product search often struggles with complex

# natural-language requests, multiple product categories,

# explicit budget constraints, and follow-up refinements.

# 

# WearQuery AI addresses these challenges by separating

# LLM-based intent interpretation from deterministic filtering,

# retrieval, ranking, and session management.

# 

# \## Key Features

# 

# \- Natural-language product discovery

# \- Multiple independent product searches

# \- Structured LLM-generated search plans

# \- Pydantic-based schema validation

# \- Deterministic price boundary enforcement

# \- Category, audience, colour and budget filtering

# \- Lexical and semantic retrieval

# \- Reciprocal Rank Fusion (RRF)

# \- Cross-encoder reranking

# \- Conversational constraint refinement

# \- Explicit session reset

# \- No-match and unsupported-request handling

# \- Configurable Gemini and OpenAI providers

# \- Interactive Streamlit application

# \- Offline demonstration mode

# 

# \## System Architecture

# 

# ```mermaid

# flowchart TD

# &#x20;   A\[User Request] --> B\[LLM Intent Planner]

# &#x20;   B --> C\[Structured Plan Validation]

# &#x20;   C --> D\[Deterministic Price Guardrail]

# &#x20;   D --> E\[Session State Management]

# &#x20;   E --> F\[Hard Metadata Filtering]

# &#x20;   G\[Product Catalogue] --> F

# &#x20;   F --> H\[Lexical Retrieval]

# &#x20;   F --> I\[Semantic Retrieval]

# &#x20;   H --> J\[Reciprocal Rank Fusion]

# &#x20;   I --> J

# &#x20;   J --> K\[Optional Cross-Encoder Reranking]

# &#x20;   K --> L\[Catalogue-Grounded Results]

# &#x20;   L --> M\[Streamlit UI or CLI]

# ```

# 

# \## Technology Stack

# 

# | Component | Technology |

# |---|---|

# | Programming | Python |

# | Generative AI | Google Gemini, OpenAI-compatible API |

# | Validation | Pydantic |

# | Embeddings | SentenceTransformers MiniLM |

# | Semantic Search | Cosine similarity |

# | Hybrid Retrieval | Lexical and dense rank fusion |

# | Reranking | MS MARCO MiniLM Cross-Encoder |

# | Frontend | Streamlit |

# | Testing | unittest, Streamlit AppTest |

# | Version Control | Git, GitHub |

# | CI Configuration | GitHub Actions |

# 

# \## Engineering Highlights

# 

# \### Constraint-Aware Retrieval

# 

# Hard metadata constraints are applied before relevance

# ranking. Products must satisfy the accepted category,

# audience, colour and price requirements.

# 

# \### Hybrid Retrieval

# 

# Lexical retrieval and dense semantic retrieval are combined

# using Reciprocal Rank Fusion rather than directly combining

# incompatible similarity scores.

# 

# \### Cross-Encoder Reranking

# 

# An optional cross-encoder reranks a bounded shortlist

# to improve query-product relevance ordering.

# 

# \### Conversational State Management

# 

# The system maintains accepted search constraints across

# follow-up requests. Refinements can target individual

# product groups without modifying unrelated groups.

# 

# \### Deterministic Price Guardrails

# 

# Live testing identified an off-by-one interpretation error

# in LLM-generated budget constraints.

# 

# A deterministic validation and correction layer was introduced

# for supported explicit, single-product English price comparisons.

# 

# For example:

# 

# \- At most AED 99: maximum price is AED 99.

# \- Under AED 99: maximum price is AED 98.

# 

# Complex budget expressions and multi-group constraints

# still depend on LLM intent interpretation.

# 

# \## Example Use Case

# 

# Initial request:

# 

# > Find women's work shirts at most 130 AED and walking

# > sneakers at most 100 AED.

# 

# Follow-up request:

# 

# > Reduce only the shirt budget to 90 AED.

# 

# The system updates the shirt budget while preserving

# the original sneaker constraints.

# 

# \## Getting Started

# 

# \### 1. Create a virtual environment

# 

# ```powershell

# py -3.10 -m venv .venv

# ```

# 

# \### 2. Install dependencies

# 

# ```powershell

# .\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt

# .\\.venv\\Scripts\\python.exe -m pip install -r requirements-ui.txt

# ```

# 

# For optional semantic retrieval and reranking:

# 

# ```powershell

# .\\.venv\\Scripts\\python.exe -m pip install -r requirements-semantic.txt

# ```

# 

# \### 3. Configure the LLM provider

# 

# ```powershell

# Copy-Item .env.example .env

# ```

# 

# Configure the local environment file:

# 

# ```dotenv

# LLM\_PROVIDER=gemini

# GEMINI\_API\_KEY=your\_api\_key

# GEMINI\_MODEL=gemini-3.1-flash-lite

# ```

# 

# Select a model available to your account.

# Never commit API keys or the `.env` file.

# 

# \### 4. Launch the graphical application

# 

# ```powershell

# .\\.venv\\Scripts\\python.exe -m streamlit run app.py --server.address 127.0.0.1

# ```

# 

# Open http://localhost:8501.

# 

# Offline demonstration buttons work without an LLM API key.

# 

# \### 5. Run the command-line application

# 

# ```powershell

# .\\.venv\\Scripts\\python.exe project.py --ranking hybrid --rerank

# ```

# 

# \### 6. Run an offline demonstration

# 

# ```powershell

# .\\.venv\\Scripts\\python.exe project.py --plan examples/session\_plan.json

# ```

# 

# \## Testing and Evaluation

# 

# 47 automated tests passed locally on Windows with Python 3.10.

# 

# | Test Category | Tests |

# |---|---:|

# | Core catalogue, planning, retrieval and session tests | 33 |

# | Price boundary regression tests | 9 |

# | Streamlit UI smoke tests | 5 |

# | Total | 47 |

# 

# Live Gemini integration, real local embedding models,

# cross-encoder reranking and price boundary behaviour

# have also been exercised through demonstration queries.

# 

# The UI tests include a mocked live planning request.

# These smoke tests are not an independent recommendation

# quality benchmark.

# 

# Run the tests:

# 

# ```powershell

# .\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v

# ```

# 

# \## Project Structure

# 

# ```text

# fashion-discovery-ai/

# ├── app.py

# ├── project.py

# ├── fashion/

# │   ├── catalog.py

# │   ├── plans.py

# │   ├── provider.py

# │   ├── retrieval.py

# │   └── session.py

# ├── examples/

# ├── tests/

# ├── docs/

# ├── .streamlit/

# ├── .github/workflows/

# ├── requirements.txt

# ├── requirements-semantic.txt

# ├── requirements-ui.txt

# ├── .env.example

# └── README.md

# ```

# 

# \## Data and Limitations

# 

# \- The application uses 24 fictional demonstration products.

# \- All prices are synthetic and expressed in AED.

# \- No real customer information or retailer inventory is included.

# \- Recommendations are grounded in stored catalogue attributes.

# \- Product images, checkout and payments are not implemented.

# \- The system is not an autonomous purchasing agent.

# \- Independent relevance benchmarking, production scaling,

# &#x20; and cloud deployment remain future work.

# \- No LLM fine-tuning is claimed for this release.

# 

# \## Project Provenance

# 

# WearQuery AI consolidates and refactors two fashion AI

# projects originally developed during the upGrad Generative

# AI programme.

# 

# The refactored application introduces unified search planning,

# strict validation, hybrid retrieval, conversational refinement,

# deterministic price guardrails, regression testing and

# an interactive graphical interface.

# 

# Original retailer datasets, credentials, persistent indexes

# and course documentation are not distributed.

# 

# \## Author

# 

# Ihjass Thasbekha

# 

# AI/ML R\&D Engineer — Generative AI, Agentic AI and Applied Machine Learning

# 

# \- \[GitHub](https://github.com/Ihjass)

# \- \[Portfolio](https://ihjass.github.io/)

# \- \[LinkedIn](https://www.linkedin.com/in/ihjass-thasbekha-i)

