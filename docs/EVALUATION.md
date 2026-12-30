# \# WearQuery AI — Evaluation

# 

# \## Verification Summary

# 

# 47 automated tests passed locally on Windows using Python 3.10.

# 

# | Test Suite | Passed |

# |---|---:|

# | Core system tests | 33/33 |

# | Price boundary regression tests | 9/9 |

# | Streamlit UI smoke tests | 5/5 |

# | Total | 47/47 |

# 

# \## Live Verification

# 

# | Scenario | Observed Result |

# |---|---|

# | White rayon kurta within AED 100 | F10, AED 69 |

# | Women's work shirts within AED 130 | F01 and F02 |

# | Walking sneakers within AED 100 | F13, F15 and F16 |

# | Reduce shirt budget to AED 90 | F01; sneaker constraints preserved |

# | Pink sneakers at most AED 99 | F15, AED 99 |

# | Pink sneakers under AED 99 | No match; maximum price AED 98 |

# | Blazers within AED 30 | No match |

# | Delete catalogue products | Unsupported |

# 

# \## Regression Analysis

# 

# Live evaluation identified incorrect interpretation of inclusive

# and exclusive budget boundaries by the LLM planner.

# 

# Prompt improvements alone did not resolve every tested case.

# 

# A deterministic correction layer was introduced for supported

# single-product English price comparisons, followed by structured

# plan revalidation.

# 

# Nine additional regression tests were added.

# 

# Both inclusive and exclusive boundary cases subsequently passed

# live verification.

# 

# \## Retrieval Verification

# 

# \- Lexical retrieval tested with the synthetic catalogue.

# \- Real SentenceTransformers embedding model exercised.

# \- Real cross-encoder reranking exercised.

# \- Hard metadata constraint enforcement verified.

# \- Independent product-group refinement verified.

# \- No-match and unsupported-request handling verified.

# 

# \## UI Verification

# 

# The Streamlit application was launched successfully on Windows.

# 

# Five automated UI tests cover:

# 

# \- Offline product discovery

# \- Independent budget refinement

# \- No-match handling

# \- Session reset

# \- Mocked live planning submission

# 

# Live price-boundary behaviour was also observed in the UI.

# 

# \## Evaluation Limitations

# 

# The current evaluation uses a catalogue of 24 fictional products

# and hand-authored smoke scenarios.

# 

# It does not establish general-purpose recommendation accuracy.

# 

# Future evaluation should include:

# 

# \- Held-out relevance benchmark

# \- Recall@K, MRR and nDCG@K

# \- Planner intent and constraint accuracy

# \- Budget violation rate

# \- Conversational constraint preservation

# \- Latency and resource consumption

# \- Concurrent-session and production load testing

# \- Provider token usage and cost measurement

# 

# GitHub-hosted CI and cloud deployment require separate verification.

