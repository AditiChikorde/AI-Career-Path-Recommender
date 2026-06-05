import math
import re
from collections import Counter, defaultdict


ANSWER_OPTIONS = [
    {
        "value": 1,
        "label": "Aware",
        "description": "I understand the idea but have not practiced it yet.",
    },
    {
        "value": 2,
        "label": "Tried",
        "description": "I have followed tutorials or completed small exercises.",
    },
    {
        "value": 3,
        "label": "Built",
        "description": "I can use this skill in guided academic or portfolio work.",
    },
    {
        "value": 4,
        "label": "Applied",
        "description": "I have used this in real projects, internships, or work.",
    },
    {
        "value": 5,
        "label": "Lead",
        "description": "I can design solutions and guide others in this area.",
    },
]


DEFAULT_CAREERS = [
    {
        "slug": "machine-learning-engineer",
        "title": "Machine Learning Engineer",
        "track": "Machine Learning",
        "level": "Intermediate",
        "description": "Builds production-ready ML models, experiments with algorithms, and turns data science prototypes into reliable software.",
        "day_to_day": "Train models, evaluate experiments, optimize pipelines, collaborate with data/product teams, and deploy model services.",
        "required_skills": ["Python", "Scikit-Learn", "PyTorch", "TensorFlow", "Algorithms", "Feature Engineering", "Model Evaluation"],
        "categories": ["Programming", "ML Concepts", "Deep Learning", "Mathematics"],
        "industries": ["Tech", "Finance", "Healthcare", "E-commerce"],
        "keywords": "machine learning model training supervised learning python pytorch tensorflow feature engineering model evaluation algorithms",
    },
    {
        "slug": "data-scientist",
        "title": "Data Scientist",
        "track": "Data Science",
        "level": "Intermediate",
        "description": "Transforms raw data into insights, predictive models, and business recommendations.",
        "day_to_day": "Explore datasets, build predictive models, explain patterns, create dashboards, and support decision making.",
        "required_skills": ["Python", "SQL", "Statistics", "Pandas", "Machine Learning", "Data Visualization", "Experimentation"],
        "categories": ["Programming", "Data Handling", "Data Science", "Mathematics", "ML Concepts"],
        "industries": ["Tech", "Finance", "Healthcare", "E-commerce"],
        "keywords": "data science analytics statistics python sql pandas visualization experimentation predictive modeling dashboard",
    },
    {
        "slug": "data-engineer",
        "title": "Data Engineer",
        "track": "Data Engineering",
        "level": "Intermediate",
        "description": "Designs data pipelines, warehouses, and infrastructure that make reliable analytics and AI possible.",
        "day_to_day": "Build ETL jobs, manage warehouses, clean data flows, monitor pipeline quality, and optimize data systems.",
        "required_skills": ["Python", "SQL", "Apache Spark", "Airflow", "Data Warehousing", "ETL", "NoSQL"],
        "categories": ["Programming", "Data Handling", "Data Engineering", "Big Data", "Data Architecture"],
        "industries": ["Tech", "Finance", "Healthcare", "E-commerce"],
        "keywords": "data engineering etl pipelines sql spark airflow warehouse big data streaming nosql database",
    },
    {
        "slug": "mlops-engineer",
        "title": "MLOps Engineer",
        "track": "Operations",
        "level": "Advanced",
        "description": "Owns the deployment, monitoring, automation, and reliability of machine learning systems.",
        "day_to_day": "Containerize models, build CI/CD, monitor drift, manage registries, and operate cloud ML platforms.",
        "required_skills": ["Docker", "Kubernetes", "MLflow", "CI/CD", "AWS", "Model Monitoring", "DVC"],
        "categories": ["MLOps", "MLOps & Cloud", "MLOps Advanced", "Cloud", "Architecture"],
        "industries": ["Tech", "Finance", "Healthcare", "E-commerce"],
        "keywords": "mlops docker kubernetes cloud ci cd model monitoring drift mlflow dvc deployment reliability",
    },
    {
        "slug": "computer-vision-engineer",
        "title": "Computer Vision Engineer",
        "track": "Computer Vision",
        "level": "Intermediate",
        "description": "Builds AI systems that understand images, videos, objects, scenes, and visual patterns.",
        "day_to_day": "Prepare visual datasets, train detection/segmentation models, evaluate accuracy, and optimize inference.",
        "required_skills": ["Python", "OpenCV", "PyTorch", "YOLO", "Image Segmentation", "CNNs", "Transfer Learning"],
        "categories": ["Programming", "Computer Vision", "CV Advanced", "Deep Learning"],
        "industries": ["Tech", "Healthcare", "Automotive", "E-commerce"],
        "keywords": "computer vision opencv yolo object detection segmentation image processing cnn transfer learning",
    },
    {
        "slug": "nlp-engineer",
        "title": "NLP Engineer",
        "track": "NLP",
        "level": "Intermediate",
        "description": "Creates systems that work with language, documents, conversations, search, and generative AI.",
        "day_to_day": "Build text pipelines, evaluate language models, create RAG systems, tune prompts, and integrate vector search.",
        "required_skills": ["Python", "Transformers", "LLMs", "HuggingFace", "Vector Databases", "RAG", "Prompt Engineering"],
        "categories": ["Programming", "NLP", "NLP Advanced", "Deep Learning"],
        "industries": ["Tech", "Finance", "Healthcare", "E-commerce"],
        "keywords": "nlp language models transformers llm rag vector database embeddings prompt engineering huggingface",
    },
    {
        "slug": "ai-product-manager",
        "title": "AI Product Manager",
        "track": "Management",
        "level": "Intermediate",
        "description": "Connects customer problems, business goals, and AI capabilities into shippable product strategy.",
        "day_to_day": "Define AI use cases, estimate ROI, write product requirements, coordinate teams, and evaluate adoption.",
        "required_skills": ["AI Strategy", "Product Roadmap", "Stakeholder Management", "Market Research", "AI Ethics", "ROI Calculation"],
        "categories": ["Management", "Product Discovery", "Product Strategy", "Strategy", "Domain Knowledge", "Leadership"],
        "industries": ["Tech", "Finance", "Healthcare", "E-commerce"],
        "keywords": "ai product manager strategy roadmap stakeholder roi ethics market research product lifecycle",
    },
    {
        "slug": "ai-research-scientist",
        "title": "AI Research Scientist",
        "track": "Research",
        "level": "Advanced",
        "description": "Explores new AI methods, reads and publishes research, and prototypes novel model architectures.",
        "day_to_day": "Read papers, run experiments, improve architectures, write research notes, and validate new ideas.",
        "required_skills": ["Mathematics", "Deep Learning Theory", "Optimization", "Research Papers", "PyTorch", "JAX"],
        "categories": ["Research", "Research Methods", "Research Reasoning", "Mathematics", "ML Concepts"],
        "industries": ["Tech", "Healthcare", "Automotive"],
        "keywords": "ai research scientist papers deep learning theory optimization mathematics experiments architecture",
    },
    {
        "slug": "ai-governance-specialist",
        "title": "AI Governance Specialist",
        "track": "Ethics",
        "level": "Intermediate",
        "description": "Ensures AI systems are responsible, explainable, privacy-aware, and aligned with policy and risk standards.",
        "day_to_day": "Review models for bias, create governance checklists, document risks, and support compliance decisions.",
        "required_skills": ["AI Ethics", "Responsible AI", "Data Privacy", "Explainability", "Bias Testing", "Governance"],
        "categories": ["Ethics", "Governance", "Domain Knowledge", "Management"],
        "industries": ["Finance", "Healthcare", "Tech"],
        "keywords": "ai governance ethics privacy fairness explainability responsible ai bias compliance policy risk",
    },
    {
        "slug": "robotics-engineer",
        "title": "Robotics Engineer",
        "track": "Robotics",
        "level": "Advanced",
        "description": "Builds intelligent robots that perceive, plan, move, and interact with physical environments.",
        "day_to_day": "Work with sensors, control systems, path planning, simulation, and embedded/edge AI deployment.",
        "required_skills": ["ROS", "C++", "Python", "Control Systems", "Path Planning", "SLAM", "Sensor Fusion"],
        "categories": ["Robotics", "Robotics Advanced", "Programming", "Mathematics"],
        "industries": ["Automotive", "Healthcare", "Tech"],
        "keywords": "robotics ros control systems path planning slam sensor fusion autonomous navigation simulation",
    },
]


DEFAULT_QUESTIONS = [
    {
        "qid": "foundation_python",
        "category": "Programming",
        "text": "When a technical project needs clean Python code, APIs, and reusable modules, what level best describes you?",
        "tracks": ["Machine Learning", "Data Science", "Data Engineering", "NLP", "Computer Vision", "Robotics"],
        "industries": [],
        "level": "foundation",
    },
    {
        "qid": "foundation_learning_evidence",
        "category": "Learning Evidence",
        "text": "How much evidence can you show for your chosen path, such as projects, papers, case studies, internships, or documented learning?",
        "tracks": [],
        "industries": [],
        "level": "foundation",
    },
    {
        "qid": "foundation_stats",
        "category": "Mathematics",
        "text": "How confidently can you explain model results using statistics, probability, and validation metrics?",
        "tracks": ["Machine Learning", "Data Science", "Research", "Ethics"],
        "industries": [],
        "level": "foundation",
    },
    {
        "qid": "data_sql",
        "category": "Data Handling",
        "text": "A team gives you messy customer/event data. How prepared are you to clean, query, and join it using SQL/data tools?",
        "tracks": ["Data Science", "Data Engineering"],
        "industries": ["Finance", "Healthcare", "E-commerce"],
        "level": "core",
    },
    {
        "qid": "ml_modeling",
        "category": "ML Concepts",
        "text": "How well can you choose, train, evaluate, and improve a machine learning model for a real problem?",
        "tracks": ["Machine Learning", "Data Science"],
        "industries": [],
        "level": "core",
    },
    {
        "qid": "ml_feature_diagnosis",
        "category": "ML Concepts",
        "text": "How prepared are you to diagnose poor model performance using features, leakage checks, error analysis, and validation strategy?",
        "tracks": ["Machine Learning", "Data Science"],
        "industries": [],
        "level": "core",
    },
    {
        "qid": "ml_experiment_tracking",
        "category": "ML Concepts",
        "text": "How well can you compare experiments, document assumptions, and decide which model is actually worth shipping?",
        "tracks": ["Machine Learning", "Research"],
        "industries": [],
        "level": "core",
    },
    {
        "qid": "deep_learning",
        "category": "Deep Learning",
        "text": "How ready are you to work with neural networks, transfer learning, and modern deep learning frameworks?",
        "tracks": ["Machine Learning", "NLP", "Computer Vision"],
        "industries": [],
        "level": "core",
    },
    {
        "qid": "data_storytelling",
        "category": "Data Science",
        "text": "How confidently can you turn analysis into a clear business or research recommendation with charts and plain-language reasoning?",
        "tracks": ["Data Science", "Management"],
        "industries": ["Finance", "Healthcare", "E-commerce", "Tech"],
        "level": "core",
    },
    {
        "qid": "data_experimentation",
        "category": "Data Science",
        "text": "How prepared are you to design an A/B test or experiment and interpret whether the result is meaningful?",
        "tracks": ["Data Science", "Management", "Research"],
        "industries": ["E-commerce", "Tech", "Finance"],
        "level": "core",
    },
    {
        "qid": "data_pipelines",
        "category": "Data Engineering",
        "text": "If data must move reliably from source systems to dashboards/models every day, how much can you own?",
        "tracks": ["Data Engineering", "Operations"],
        "industries": ["Finance", "Healthcare", "E-commerce"],
        "level": "core",
    },
    {
        "qid": "data_quality",
        "category": "Data Engineering",
        "text": "How ready are you to monitor data quality, handle schema changes, and debug broken pipelines?",
        "tracks": ["Data Engineering"],
        "industries": ["Finance", "Healthcare", "E-commerce", "Tech"],
        "level": "core",
    },
    {
        "qid": "data_modeling",
        "category": "Data Architecture",
        "text": "How confidently can you design tables, indexes, partitions, and warehouse models for analytics or ML use cases?",
        "tracks": ["Data Engineering"],
        "industries": ["Finance", "Healthcare", "E-commerce", "Tech"],
        "level": "core",
    },
    {
        "qid": "mlops_delivery",
        "category": "MLOps",
        "text": "How comfortable are you deploying, versioning, monitoring, and maintaining ML systems after launch?",
        "tracks": ["Operations", "Machine Learning"],
        "industries": ["Tech", "Finance", "Healthcare"],
        "level": "core",
    },
    {
        "qid": "mlops_incident",
        "category": "MLOps",
        "text": "If a deployed model starts producing unreliable outputs, how prepared are you to investigate, rollback, and communicate the incident?",
        "tracks": ["Operations"],
        "industries": ["Tech", "Finance", "Healthcare"],
        "level": "core",
    },
    {
        "qid": "cloud_architecture",
        "category": "Cloud",
        "text": "How ready are you to choose cloud services, storage, compute, and security controls for an AI application?",
        "tracks": ["Operations", "Data Engineering"],
        "industries": ["Tech", "Finance", "Healthcare", "E-commerce"],
        "level": "core",
    },
    {
        "qid": "nlp_llm",
        "category": "NLP",
        "text": "How prepared are you to build language AI features such as chatbots, RAG, semantic search, or document analysis?",
        "tracks": ["NLP"],
        "industries": ["Finance", "Healthcare", "E-commerce", "Tech"],
        "level": "core",
    },
    {
        "qid": "nlp_evaluation",
        "category": "NLP",
        "text": "How well can you evaluate LLM/NLP outputs for correctness, hallucination, toxicity, retrieval quality, and user usefulness?",
        "tracks": ["NLP", "Ethics"],
        "industries": ["Finance", "Healthcare", "E-commerce", "Tech"],
        "level": "core",
    },
    {
        "qid": "prompt_workflows",
        "category": "NLP Advanced",
        "text": "How confidently can you design prompt workflows, retrieval context, and guardrails for a useful GenAI feature?",
        "tracks": ["NLP", "Management"],
        "industries": ["Tech", "Finance", "Healthcare", "E-commerce"],
        "level": "core",
    },
    {
        "qid": "cv_systems",
        "category": "Computer Vision",
        "text": "How ready are you to build image/video systems such as detection, segmentation, or visual inspection?",
        "tracks": ["Computer Vision"],
        "industries": ["Healthcare", "Automotive", "E-commerce", "Tech"],
        "level": "core",
    },
    {
        "qid": "cv_data_labeling",
        "category": "Computer Vision",
        "text": "How prepared are you to collect, label, augment, and evaluate visual datasets for real-world model performance?",
        "tracks": ["Computer Vision"],
        "industries": ["Healthcare", "Automotive", "E-commerce", "Tech"],
        "level": "core",
    },
    {
        "qid": "cv_deployment",
        "category": "CV Advanced",
        "text": "How ready are you to optimize a vision model for latency, edge devices, camera conditions, or production constraints?",
        "tracks": ["Computer Vision", "Robotics"],
        "industries": ["Automotive", "Healthcare", "Tech"],
        "level": "core",
    },
    {
        "qid": "robotics_systems",
        "category": "Robotics",
        "text": "How prepared are you to work with robot perception, control, simulation, navigation, or ROS?",
        "tracks": ["Robotics"],
        "industries": ["Automotive", "Healthcare", "Tech"],
        "level": "core",
    },
    {
        "qid": "robotics_safety",
        "category": "Robotics",
        "text": "How well can you reason about robot safety, failure modes, testing in simulation, and real-world deployment risk?",
        "tracks": ["Robotics", "Ethics"],
        "industries": ["Automotive", "Healthcare", "Tech"],
        "level": "core",
    },
    {
        "qid": "robotics_sensor_fusion",
        "category": "Robotics Advanced",
        "text": "How prepared are you to combine sensor inputs such as cameras, lidar, IMU, GPS, or encoders for navigation?",
        "tracks": ["Robotics"],
        "industries": ["Automotive", "Tech"],
        "level": "core",
    },
    {
        "qid": "product_strategy",
        "category": "Management",
        "text": "How confidently can you convert an AI idea into requirements, roadmap, stakeholders, and business value?",
        "tracks": ["Management"],
        "industries": ["Tech", "Finance", "Healthcare", "E-commerce"],
        "level": "core",
    },
    {
        "qid": "pm_user_problem",
        "category": "Product Discovery",
        "text": "How well can you identify a real user problem, decide whether AI is appropriate, and define success metrics?",
        "tracks": ["Management"],
        "industries": ["Tech", "Finance", "Healthcare", "E-commerce"],
        "level": "core",
    },
    {
        "qid": "pm_tradeoffs",
        "category": "Product Strategy",
        "text": "How confidently can you compare AI solution trade-offs around cost, latency, risk, accuracy, and user trust?",
        "tracks": ["Management"],
        "industries": ["Tech", "Finance", "Healthcare", "E-commerce"],
        "level": "core",
    },
    {
        "qid": "pm_metrics",
        "category": "Product Strategy",
        "text": "How prepared are you to define AI product metrics such as adoption, task success, accuracy thresholds, cost, and user trust?",
        "tracks": ["Management"],
        "industries": ["Tech", "Finance", "Healthcare", "E-commerce"],
        "level": "core",
    },
    {
        "qid": "pm_delivery",
        "category": "Leadership",
        "text": "How well can you coordinate engineers, data scientists, designers, and stakeholders to ship an AI feature responsibly?",
        "tracks": ["Management"],
        "industries": ["Tech", "Finance", "Healthcare", "E-commerce"],
        "level": "core",
    },
    {
        "qid": "responsible_ai",
        "category": "Ethics",
        "text": "How prepared are you to evaluate AI risks such as bias, privacy, explainability, and misuse?",
        "tracks": ["Ethics", "Management", "Research"],
        "industries": ["Finance", "Healthcare", "Tech"],
        "level": "core",
    },
    {
        "qid": "ethics_audit",
        "category": "Ethics",
        "text": "How prepared are you to audit an AI system for bias, privacy, explainability, and compliance concerns?",
        "tracks": ["Ethics"],
        "industries": ["Finance", "Healthcare", "Tech"],
        "level": "core",
    },
    {
        "qid": "ethics_policy",
        "category": "Governance",
        "text": "How well can you translate responsible-AI principles into checklists, documentation, review gates, or policy recommendations?",
        "tracks": ["Ethics"],
        "industries": ["Finance", "Healthcare", "Tech"],
        "level": "core",
    },
    {
        "qid": "ethics_red_team",
        "category": "Ethics",
        "text": "How prepared are you to red-team an AI system for harmful outputs, privacy leakage, bias, or unsafe behavior?",
        "tracks": ["Ethics", "NLP"],
        "industries": ["Tech", "Finance", "Healthcare"],
        "level": "core",
    },
    {
        "qid": "ethics_documentation",
        "category": "Governance",
        "text": "How confidently can you write model cards, data sheets, risk notes, or approval documentation for an AI system?",
        "tracks": ["Ethics", "Management", "Research"],
        "industries": ["Finance", "Healthcare", "Tech"],
        "level": "core",
    },
    {
        "qid": "research_papers",
        "category": "Research",
        "text": "How comfortable are you reading an AI paper, identifying the method, assumptions, experiments, and limitations?",
        "tracks": ["Research"],
        "industries": ["Tech", "Healthcare", "Automotive"],
        "level": "core",
    },
    {
        "qid": "research_experiments",
        "category": "Research Methods",
        "text": "How prepared are you to design a small experiment, compare baselines, track results, and explain what changed?",
        "tracks": ["Research"],
        "industries": ["Tech", "Healthcare", "Automotive"],
        "level": "core",
    },
    {
        "qid": "research_reasoning",
        "category": "Research Reasoning",
        "text": "How well can you reason about model behavior using mathematics, error analysis, and evidence rather than only intuition?",
        "tracks": ["Research"],
        "industries": [],
        "level": "core",
    },
    {
        "qid": "research_reproduction",
        "category": "Research Methods",
        "text": "How prepared are you to reproduce a paper's results, compare baselines, and explain why your result differs?",
        "tracks": ["Research"],
        "industries": ["Tech", "Healthcare", "Automotive"],
        "level": "core",
    },
    {
        "qid": "research_writing",
        "category": "Research",
        "text": "How confidently can you write a clear research summary with problem, method, experiment, result, and limitation sections?",
        "tracks": ["Research"],
        "industries": ["Tech", "Healthcare", "Automotive"],
        "level": "core",
    },
    {
        "qid": "finance_ai",
        "category": "Finance AI",
        "text": "For finance/fintech AI, how ready are you for fraud detection, risk scoring, forecasting, or compliance-aware models?",
        "tracks": ["Data Science", "Machine Learning", "Ethics"],
        "industries": ["Finance"],
        "level": "industry",
    },
    {
        "qid": "healthcare_ai",
        "category": "Healthcare AI",
        "text": "For healthcare AI, how ready are you for privacy-sensitive data, medical imaging, clinical workflows, or bioinformatics?",
        "tracks": ["Data Science", "Computer Vision", "Ethics"],
        "industries": ["Healthcare"],
        "level": "industry",
    },
    {
        "qid": "retail_ai",
        "category": "Retail AI",
        "text": "For e-commerce/retail AI, how ready are you for recommendation engines, customer segmentation, or dynamic pricing?",
        "tracks": ["Data Science", "Machine Learning", "NLP"],
        "industries": ["E-commerce"],
        "level": "industry",
    },
    {
        "qid": "auto_ai",
        "category": "Auto AI",
        "text": "For automotive AI, how ready are you for perception, sensor fusion, autonomous systems, or edge deployment?",
        "tracks": ["Computer Vision", "Robotics", "Operations"],
        "industries": ["Automotive"],
        "level": "industry",
    },
    {
        "qid": "senior_architecture",
        "category": "Architecture",
        "text": "How ready are you to design scalable systems, make trade-offs, and mentor others through implementation?",
        "tracks": ["Operations", "Management", "Research", "Data Engineering"],
        "industries": [],
        "level": "senior",
    },
]


DEFAULT_LEARNING_RESOURCES = [
    {"skill": "Python", "name": "Python for Everybody Specialization", "platform": "Coursera", "type": "Course", "duration": "3-4 months", "url": "https://www.coursera.org/specializations/python"},
    {"skill": "SQL", "name": "SQL for Data Science", "platform": "Coursera", "type": "Course", "duration": "4 weeks", "url": "https://www.coursera.org/learn/sql-for-data-science"},
    {"skill": "Statistics", "name": "Practical Statistics for Data Scientists", "platform": "Book / O'Reilly", "type": "Book", "duration": "3 weeks", "url": ""},
    {"skill": "PyTorch", "name": "PyTorch for Deep Learning", "platform": "freeCodeCamp", "type": "Course", "duration": "25 hours", "url": ""},
    {"skill": "TensorFlow", "name": "TensorFlow Developer Certificate Prep", "platform": "DeepLearning.AI", "type": "Certificate", "duration": "4 months", "url": ""},
    {"skill": "Scikit-Learn", "name": "Machine Learning with Python", "platform": "IBM / Coursera", "type": "Course", "duration": "5 weeks", "url": ""},
    {"skill": "Feature Engineering", "name": "Feature Engineering for Machine Learning", "platform": "Kaggle Learn", "type": "Hands-on", "duration": "1 week", "url": ""},
    {"skill": "Model Evaluation", "name": "Model Validation", "platform": "Kaggle Learn", "type": "Hands-on", "duration": "1 week", "url": ""},
    {"skill": "Pandas", "name": "Pandas Micro-course", "platform": "Kaggle Learn", "type": "Hands-on", "duration": "1 week", "url": ""},
    {"skill": "Data Visualization", "name": "Data Visualization with Python", "platform": "freeCodeCamp", "type": "Course", "duration": "8 hours", "url": ""},
    {"skill": "Apache Spark", "name": "Big Data with Spark and Python", "platform": "Udemy", "type": "Course", "duration": "15 hours", "url": ""},
    {"skill": "Airflow", "name": "Apache Airflow Fundamentals", "platform": "Astronomer", "type": "Certification", "duration": "10 hours", "url": ""},
    {"skill": "Data Warehousing", "name": "Data Warehousing Concepts", "platform": "Snowflake University", "type": "Course", "duration": "20 hours", "url": ""},
    {"skill": "Docker", "name": "Docker and Kubernetes Practical Guide", "platform": "Udemy", "type": "Course", "duration": "25 hours", "url": ""},
    {"skill": "Kubernetes", "name": "Kubernetes for Beginners", "platform": "KodeKloud", "type": "Hands-on", "duration": "10 hours", "url": ""},
    {"skill": "MLflow", "name": "MLflow Tracking and Model Registry", "platform": "Databricks", "type": "Guide", "duration": "1 week", "url": ""},
    {"skill": "OpenCV", "name": "OpenCV Bootcamp", "platform": "OpenCV University", "type": "Course", "duration": "6 weeks", "url": ""},
    {"skill": "YOLO", "name": "Object Detection with YOLO", "platform": "Roboflow", "type": "Project", "duration": "1 week", "url": ""},
    {"skill": "Transformers", "name": "NLP Specialization", "platform": "DeepLearning.AI", "type": "Specialization", "duration": "4 months", "url": ""},
    {"skill": "LLMs", "name": "Generative AI with LLMs", "platform": "Coursera / AWS", "type": "Course", "duration": "3 weeks", "url": ""},
    {"skill": "Vector Databases", "name": "Vector Databases from Embeddings to Apps", "platform": "DeepLearning.AI", "type": "Short Course", "duration": "1 week", "url": ""},
    {"skill": "ROS", "name": "ROS for Beginners", "platform": "The Construct", "type": "Hands-on", "duration": "2 weeks", "url": ""},
    {"skill": "AI Ethics", "name": "Responsible AI Practices", "platform": "Google Cloud Skills Boost", "type": "Course", "duration": "1 week", "url": ""},
    {"skill": "Product Roadmap", "name": "AI Product Management", "platform": "Duke / Coursera", "type": "Specialization", "duration": "2 months", "url": ""},
]


DEFAULT_PROJECTS = [
    {"skill": "Python", "title": "Build a CLI Skill Inventory Analyzer", "difficulty": "Beginner", "description": "Parse a resume/profile and summarize technical strengths with simple Python scripts."},
    {"skill": "SQL", "title": "Career Dataset Analytics Warehouse", "difficulty": "Beginner", "description": "Design tables and SQL queries for users, assessments, careers, and progress."},
    {"skill": "Machine Learning", "title": "Career Fit Classifier", "difficulty": "Intermediate", "description": "Train a classifier that predicts career tracks from profile and assessment signals."},
    {"skill": "Feature Engineering", "title": "Job Profile Feature Builder", "difficulty": "Intermediate", "description": "Convert raw skills, interests, and industries into model-ready features."},
    {"skill": "Data Visualization", "title": "Career Progress Dashboard", "difficulty": "Beginner", "description": "Create charts showing missing skills, roadmap progress, and confidence changes."},
    {"skill": "Apache Spark", "title": "Large-Scale Job Trend Pipeline", "difficulty": "Advanced", "description": "Process job postings and extract trending AI skills using Spark."},
    {"skill": "Docker", "title": "Containerized ML Recommendation API", "difficulty": "Intermediate", "description": "Package the Flask recommender and MongoDB config for local deployment."},
    {"skill": "Model Monitoring", "title": "Recommendation Drift Monitor", "difficulty": "Advanced", "description": "Track whether recommendation scores change as users update profiles."},
    {"skill": "OpenCV", "title": "Visual Defect Detector", "difficulty": "Intermediate", "description": "Train a small image classifier or object detector on a public image dataset."},
    {"skill": "LLMs", "title": "RAG Career Advisor", "difficulty": "Intermediate", "description": "Build a retrieval-based assistant over career descriptions and learning resources."},
    {"skill": "Vector Databases", "title": "Semantic Course Search", "difficulty": "Intermediate", "description": "Search courses/projects by skill gaps using embeddings and vector similarity."},
    {"skill": "ROS", "title": "Simulated Robot Navigation", "difficulty": "Advanced", "description": "Use ROS/Gazebo to navigate a simple environment with path planning."},
    {"skill": "AI Ethics", "title": "Bias and Explainability Audit", "difficulty": "Intermediate", "description": "Audit a model for fairness, privacy risks, and explainability gaps."},
    {"skill": "Product Roadmap", "title": "AI Product Requirements Pack", "difficulty": "Beginner", "description": "Write a PRD, success metrics, risk register, and rollout plan for an AI feature."},
]


def reference_seed_payload():
    return {
        "careers": DEFAULT_CAREERS,
        "assessment_questions": [{**q, "answer_options": ANSWER_OPTIONS} for q in DEFAULT_QUESTIONS],
        "learning_resources": DEFAULT_LEARNING_RESOURCES,
        "project_suggestions": DEFAULT_PROJECTS,
    }


def normalize_text(value):
    if isinstance(value, list):
        value = " ".join(str(v) for v in value)
    return re.sub(r"[^a-z0-9+#. ]+", " ", str(value).lower())


def token_set(value):
    return {token for token in normalize_text(value).split() if token}


def cosine_similarity_fallback(query, docs):
    query_counts = Counter(normalize_text(query).split())
    doc_counts = [Counter(normalize_text(doc).split()) for doc in docs]

    def cosine(a, b):
        common = set(a) & set(b)
        numerator = sum(a[t] * b[t] for t in common)
        denom_a = math.sqrt(sum(v * v for v in a.values()))
        denom_b = math.sqrt(sum(v * v for v in b.values()))
        return numerator / (denom_a * denom_b) if denom_a and denom_b else 0

    return [cosine(query_counts, doc) for doc in doc_counts]


def text_similarities(query, docs):
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        matrix = TfidfVectorizer(stop_words="english").fit_transform([query] + docs)
        scores = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
        return [float(score) for score in scores], "TF-IDF cosine similarity (scikit-learn)"
    except Exception:
        return cosine_similarity_fallback(query, docs), "Token cosine similarity fallback"


def build_category_scores(responses, questions):
    question_map = {q.get("qid"): q for q in questions}
    category_values = defaultdict(list)
    normalized_responses = {}

    for qid, raw_value in (responses or {}).items():
        question = question_map.get(qid, {})
        category = question.get("category")
        try:
            value = int(raw_value)
        except (TypeError, ValueError):
            continue
        value = max(1, min(value, 5))
        if category:
            category_values[category].append(value)
        normalized_responses[qid] = {
            "value": value,
            "category": category,
            "question": question.get("text", ""),
        }

    category_scores = {
        category: round(sum(values) / len(values), 2)
        for category, values in category_values.items()
        if values
    }
    return category_scores, normalized_responses


def analyze_skill_gap(current_skills, career):
    current = {skill.lower().strip() for skill in current_skills or []}
    required = career.get("required_skills", []) if isinstance(career, dict) else []
    return [skill for skill in required if skill.lower().strip() not in current]


def recommend_career(profile, responses, careers, questions):
    skills = profile.get("skills", [])
    interests = profile.get("interests", [])
    industries = profile.get("industries", [])
    education = profile.get("education", {})
    experience = profile.get("experience", {})
    category_scores, normalized_responses = build_category_scores(responses, questions)

    query = " ".join([
        " ".join(skills),
        " ".join(interests),
        " ".join(industries),
        education.get("field", ""),
        education.get("degree", ""),
        experience.get("role", ""),
    ])
    docs = [
        " ".join([
            career.get("title", ""),
            career.get("track", ""),
            career.get("description", ""),
            " ".join(career.get("required_skills", [])),
            " ".join(career.get("categories", [])),
            " ".join(career.get("industries", [])),
            career.get("keywords", ""),
        ])
        for career in careers
    ]
    similarities, model_name = text_similarities(query, docs)
    skill_tokens = token_set(skills)
    track_weights = {
        "Management": {"skills": 18, "assessment": 34, "interests": 30, "industry": 12, "profile_similarity": 6},
        "Ethics": {"skills": 18, "assessment": 36, "interests": 30, "industry": 10, "profile_similarity": 6},
        "Research": {"skills": 24, "assessment": 40, "interests": 25, "industry": 6, "profile_similarity": 5},
    }
    default_weights = {"skills": 35, "assessment": 30, "interests": 20, "industry": 10, "profile_similarity": 5}

    scored = []
    for index, career in enumerate(careers):
        weights = track_weights.get(career.get("track"), default_weights)
        required = career.get("required_skills", [])
        required_tokens = [token_set(skill) for skill in required]
        matched_required = sum(
            1 for req_tokens in required_tokens
            if req_tokens and (req_tokens <= skill_tokens or req_tokens & skill_tokens)
        )
        skill_score = matched_required / len(required) if required else 0
        interest_score = 1 if career.get("track") in interests else 0
        industry_overlap = set(industries or []) & set(career.get("industries", []))
        industry_score = len(industry_overlap) / max(len(industries or []), 1)
        relevant_categories = career.get("categories", [])
        assessment_values = [
            category_scores[category] / 5
            for category in relevant_categories
            if category in category_scores
        ]
        assessment_score = sum(assessment_values) / len(assessment_values) if assessment_values else 0
        text_score = similarities[index] if index < len(similarities) else 0

        final = (
            skill_score * weights["skills"]
            + assessment_score * weights["assessment"]
            + interest_score * weights["interests"]
            + industry_score * weights["industry"]
            + text_score * weights["profile_similarity"]
        )
        scored.append({
            "career": career,
            "score": round(final, 2),
            "breakdown": {
                "skills": round(skill_score * weights["skills"], 2),
                "assessment": round(assessment_score * weights["assessment"], 2),
                "interests": round(interest_score * weights["interests"], 2),
                "industry": round(industry_score * weights["industry"], 2),
                "profile_similarity": round(text_score * weights["profile_similarity"], 2),
            },
        })

    scored.sort(key=lambda item: item["score"], reverse=True)
    best = scored[0] if scored else {"career": {}, "score": 0, "breakdown": {}}
    alternatives = scored[1:4]

    return {
        "primary_recommendation": best["career"].get("title", "AI Learner"),
        "career_slug": best["career"].get("slug", ""),
        "career": best["career"],
        "confidence_score": min(100, max(35, round(best["score"], 2))),
        "alternative_recommendations": [
            {
                "title": item["career"].get("title"),
                "slug": item["career"].get("slug"),
                "confidence_score": min(100, max(25, round(item["score"], 2))),
            }
            for item in alternatives
        ],
        "score_breakdown": best["breakdown"],
        "category_scores": category_scores,
        "normalized_responses": normalized_responses,
        "model_used": model_name,
    }


def suggest_learning_path(missing_skills, resources, projects, progress=None):
    progress = progress or {}
    completed_skills = set(progress.get("completed_skills", []))
    completed_resources = set(progress.get("completed_resources", []))
    completed_projects = set(progress.get("completed_projects", []))

    learning_path = []
    project_path = []
    for skill in missing_skills:
        if skill in completed_skills:
            continue

        matches = [resource for resource in resources if resource.get("skill", "").lower() == skill.lower()]
        if not matches:
            matches = [{
                "skill": skill,
                "name": f"{skill} Professional Practice Plan",
                "platform": "Self-guided",
                "type": "Learning Plan",
                "duration": "2-3 weeks",
                "url": "",
            }]
        for resource in matches[:2]:
            item_id = f"{skill}:{resource.get('name')}"
            learning_path.append({
                **resource,
                "id": item_id,
                "completed": item_id in completed_resources,
            })

        project_matches = [project for project in projects if project.get("skill", "").lower() == skill.lower()]
        if not project_matches:
            project_matches = [{
                "skill": skill,
                "title": f"{skill} Portfolio Mini Project",
                "difficulty": "Intermediate",
                "description": f"Create a small portfolio artifact that demonstrates practical {skill} ability.",
            }]
        for project in project_matches[:1]:
            item_id = f"{skill}:{project.get('title')}"
            project_path.append({
                **project,
                "id": item_id,
                "completed": item_id in completed_projects,
            })

    total_items = len(learning_path) + len(project_path)
    completed_count = sum(1 for item in learning_path if item["completed"]) + sum(1 for item in project_path if item["completed"])
    progress_percent = round((completed_count / total_items) * 100, 2) if total_items else 100

    return {
        "learning_path": learning_path,
        "project_suggestions": project_path,
        "progress_percent": progress_percent,
        "completed_count": completed_count,
        "total_items": total_items,
    }
