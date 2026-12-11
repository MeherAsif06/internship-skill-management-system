"""Exact category, subcategory, city, expiry, and strict matching rules."""

from datetime import date, datetime, timezone
import re

ALLOWED_CITIES: tuple[str, ...] = ("Peshawar", "Islamabad", "Lahore")

CATEGORY_SUBCATEGORIES: dict[str, tuple[str, ...]] = {
    "Software & Web Development": (
        "Frontend Development",
        "Backend Development",
        "Full-Stack Development",
        "Python Development",
        "Java Development",
        "Mobile App Development",
        "Software Testing / QA",
        "DevOps",
        "Cloud Computing",
        "UI/UX Development",
    ),
    "Data Science & AI": (
        "Data Analysis",
        "Data Science",
        "Machine Learning",
        "Deep Learning",
        "Artificial Intelligence",
        "Computer Vision",
        "NLP",
        "Data Engineering",
        "Business Intelligence",
    ),
    "Engineering & Technical": (
        "Electrical Engineering",
        "Mechanical Engineering",
        "Civil Engineering",
        "Electronics Engineering",
        "Embedded Systems",
        "Robotics & Automation",
        "Telecommunications Engineering",
        "Network Engineering",
        "Power & Energy Engineering",
        "Chemical Engineering",
        "Industrial Engineering",
        "Mechatronics Engineering",
    ),
    "Finance & Accounting": (
        "Financial Accounting",
        "Auditing",
        "Taxation",
        "Corporate Finance",
        "Financial Analysis",
        "Banking & Treasury",
        "Investment & Research",
        "Risk Management",
        "ACCA / Chartered Accountancy",
        "FinTech",
        "Bookkeeping",
    ),
    "Marketing & Business": (
        "Digital Marketing",
        "Social Media Marketing",
        "SEO",
        "Content Marketing",
        "Content Writing",
        "Graphic Design",
        "Business Development",
        "Sales & Growth",
        "Market Research",
        "E-Commerce",
        "Brand Management",
        "Public Relations",
    ),
    "Management & HR": (
        "Human Resources (HR)",
        "Recruitment & Talent Acquisition",
        "Project Management",
        "Operations Management",
        "Business Administration",
        "Office Administration",
        "Supply Chain Management",
        "Procurement",
        "Logistics Management",
        "Event Management",
        "Organizational Development",
    ),
    "Healthcare & Medical": (
        "Clinical & Hospital Training",
        "Pharmacy & Pharmacology",
        "Nursing & Patient Care",
        "Public Health",
        "Medical Research",
        "Healthcare Administration",
        "Medical Laboratory Technology",
        "Nutrition & Dietetics",
        "Physiotherapy",
        "Biotechnology",
        "Health Informatics",
    ),
    "Education & Research": (
        "Teaching & Academic Support",
        "Curriculum Development",
        "Educational Technology",
        "Academic Research",
        "Scientific Research",
        "Environmental Research",
        "Research Assistant",
        "Educational Administration",
        "Special Education",
        "Training & Development",
        "Library & Information Science",
    ),
}

ALLOWED_CATEGORIES: tuple[str, ...] = tuple(CATEGORY_SUBCATEGORIES.keys())

ALLOWED_SUBCATEGORIES: tuple[str, ...] = tuple(
    sub for subs in CATEGORY_SUBCATEGORIES.values() for sub in subs
)

SUBCATEGORY_TO_CATEGORY: dict[str, str] = {
    sub: cat for cat, subs in CATEGORY_SUBCATEGORIES.items() for sub in subs
}

# Non-technical roles whose titles should not be classified into Software or Data/AI
# merely because they write or market about tech/AI topics.
NON_TECH_TITLE_MARKERS: tuple[str, ...] = (
    "content writing",
    "content writer",
    "copywriter",
    "copywriting",
    "social media",
    "digital marketing",
    "graphic design",
    "sales",
    "seo intern",
    "brand",
    "public relations",
)

TECH_ROLE_TITLE_MARKERS: tuple[str, ...] = (
    "developer",
    "engineer",
    "programmer",
    "software",
    "data scientist",
    "data analyst",
    "machine learning",
    "deep learning",
    "ai engineer",
    "ai developer",
    "devops",
    "qa",
    "tester",
)

TECHNICAL_SUBCATEGORIES: frozenset[str] = frozenset(
    CATEGORY_SUBCATEGORIES["Software & Web Development"]
    + CATEGORY_SUBCATEGORIES["Data Science & AI"]
)

SUBCATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    # 1. Software & Web Development
    "Frontend Development": ("frontend", "front-end", "react", "angular", "vue.js", "next.js", "tailwind css"),
    "Backend Development": ("backend", "back-end", "fastapi", "django", "flask", "node.js", "express.js", "spring boot", "laravel", "rest api"),
    "Full-Stack Development": ("full-stack", "full stack", "fullstack", "mern stack", "mean stack"),
    "Python Development": ("python developer", "python intern", "python programming", "django", "fastapi", "flask"),
    "Java Development": ("java developer", "java intern", "spring boot", "j2ee", "hibernate"),
    "Mobile App Development": ("mobile app", "android developer", "ios developer", "flutter", "react native", "kotlin", "swift"),
    "Software Testing / QA": ("software testing", "qa engineer", "quality assurance", "sqa", "automation testing", "selenium", "cypress", "manual testing", "qa & validation"),
    "DevOps": ("devops", "ci/cd", "docker", "kubernetes", "jenkins", "terraform", "linux administrator"),
    "Cloud Computing": ("cloud computing", "cloud engineer", "aws", "microsoft azure", "google cloud", "gcp"),
    "UI/UX Development": ("ui/ux", "ui ux", "user interface", "user experience", "figma", "wireframing", "prototyping"),
    # 2. Data Science & AI
    "Data Analysis": ("data analysis", "data analyst", "data analytics", "power bi", "tableau", "sql analytics", "reporting analyst"),
    "Data Science": ("data science", "data scientist", "predictive modeling", "statistical modeling", "pandas", "numpy"),
    "Machine Learning": ("machine learning", "ml engineer", "scikit-learn", "ml model"),
    "Deep Learning": ("deep learning", "neural network", "pytorch", "tensorflow", "convolutional neural"),
    "Artificial Intelligence": ("artificial intelligence", "ai developer", "ai engineer", "ai model", "generative ai", "llm"),
    "Computer Vision": ("computer vision", "opencv", "image processing", "object detection"),
    "NLP": ("nlp", "natural language processing", "text processing", "language model"),
    "Data Engineering": ("data engineering", "data engineer", "etl pipeline", "data pipeline", "apache spark", "airflow", "data warehouse"),
    "Business Intelligence": ("business intelligence", "power bi", "tableau", "bi developer", "bi analyst"),
    # 3. Engineering & Technical
    "Electrical Engineering": ("electrical engineering", "electrical engineer", "electrical / electronics", "electrical/electronics", "substation", "switchgear"),
    "Mechanical Engineering": ("mechanical engineering", "mechanical engineer", "hvac", "solidworks", "thermodynamics", "auto mechanic", "engine fitter"),
    "Civil Engineering": ("civil engineering", "civil engineer", "structural engineering", "site engineer", "quantity surveyor"),
    "Electronics Engineering": ("electronics engineering", "electronics engineer", "mechanical and electronic", "electrical and electronic", "ic designer", "junior ic designer", "chip design", "vlsi", "pcb design"),
    "Embedded Systems": ("embedded", "firmware", "microcontroller", "arduino", "stm32", "iot hardware", "rtos"),
    "Robotics & Automation": ("robotics", "industrial automation", "plc", "scada", "control systems"),
    "Telecommunications Engineering": ("telecommunications", "telecom engineer", "rf engineer", "5g", "fiber optic"),
    "Network Engineering": ("network engineering", "network engineer", "intern (networking)", "ccna", "cisco", "routing", "switching", "noc"),
    "Power & Energy Engineering": ("power & energy", "power engineering", "energy engineering", "national grid", "ntdc", "tesco", "thermal power", "wapda", "iesco", "renewable energy"),
    "Chemical Engineering": ("chemical engineering", "chemical engineer", "process engineer", "petrochemical"),
    "Industrial Engineering": ("industrial engineering", "industrial engineer", "lean manufacturing", "production planning"),
    "Mechatronics Engineering": ("mechatronics engineering", "mechatronics engineer", "mechatronic"),
    # 4. Finance & Accounting
    "Financial Accounting": ("financial accounting", "accounts, finance", "accounts and finance", "finance & accounting", "finance intern", "accountant", "general ledger", "m.com", "b.com"),
    "Auditing": ("audit", "auditing", "internal audit", "external audit"),
    "Taxation": ("taxation", "income tax", "sales tax", "tax intern", "tax compliance"),
    "Corporate Finance": ("corporate finance", "mba finance", "ma in finance", "bba (hons) in finance", "finance intern"),
    "Financial Analysis": ("financial analysis", "financial analyst", "valuation", "budgeting", "financial forecasting"),
    "Banking & Treasury": ("banking", "treasury", "teller", "credit analyst", "islamic banking"),
    "Investment & Research": ("investment", "equity research", "portfolio management", "asset management"),
    "Risk Management": ("risk management", "credit risk", "operational risk"),
    "ACCA / Chartered Accountancy": ("acca", "chartered accountancy", "ca trainee", "ca inter", "cma inter", "icap"),
    "FinTech": ("fintech", "digital payments", "mobile banking", "payment gateway"),
    "Bookkeeping": ("bookkeeping", "bookkeeper", "quickbooks", "xero", "accounts payable", "accounts receivable"),
    # 5. Marketing & Business
    "Digital Marketing": ("digital marketing", "online marketing", "performance marketing", "google ads", "meta ads"),
    "Social Media Marketing": ("social media marketing", "social media content", "social media intern", "instagram marketing", "facebook ads"),
    "SEO": ("seo", "search engine optimization", "search intent", "keyword research", "backlinks"),
    "Content Marketing": ("content marketing", "content strategy", "content planning"),
    "Content Writing": ("content writing", "content writer", "blog posts", "copywriting", "copywriter", "proofreading"),
    "Graphic Design": ("graphic design", "graphic designer", "photoshop", "illustrator", "canva", "visual design"),
    "Business Development": ("business development intern", "business development trainee", "b2b sales", "client acquisition"),
    "Sales & Growth": ("sales intern", "growth associate", "gtm & growth", "sales trainee", "revenue growth"),
    "Market Research": ("market research", "consumer research", "survey analysis", "competitor analysis"),
    "E-Commerce": ("e-commerce", "ecommerce", "ebay", "amazon", "shopify", "daraz"),
    "Brand Management": ("brand management", "brand marketing", "brand strategy", "brand intern"),
    "Public Relations": ("public relations", "media relations", "corporate communications"),
    # 6. Management & HR
    "Human Resources (HR)": ("human resources", "human resource intern", "hr intern", "hr trainee", "it/mis and hr", "human resource management"),
    "Recruitment & Talent Acquisition": ("talent acquisition", "recruitment intern", "recruitment trainee", "recruiter intern", "talent sourcing"),
    "Project Management": ("project management", "project coordinator", "project intern", "scrum", "agile"),
    "Operations Management": ("operations management", "operations intern", "operations trainee"),
    "Business Administration": ("management trainee", "mto", "management training program", "business administration", "bba"),
    "Office Administration": ("office administration", "admin intern", "office coordinator", "data entry operator", "judicial record digitization"),
    "Supply Chain Management": ("supply chain", "inventory management", "demand planning"),
    "Procurement": ("procurement", "purchasing", "vendor management", "tendering"),
    "Logistics Management": ("logistics", "fleet management", "warehousing", "dispatch"),
    "Event Management": ("event management", "event coordinator", "conference management"),
    "Organizational Development": ("organizational development", "change management", "organizational culture", "people operations"),
    # 7. Healthcare & Medical
    "Clinical & Hospital Training": ("clinical", "hospital", "house job", "medical intern", "residency", "fcps", "mcps", "postgraduate trainee", "medical specialties"),
    "Pharmacy & Pharmacology": ("pharmacy", "pharmacist", "pharmacology", "pharmaceutical"),
    "Nursing & Patient Care": ("nursing", "nurse", "charge nurse", "patient care", "midwifery"),
    "Public Health": ("public health", "epidemiology", "community health", "polio", "world health organization", "immunization"),
    "Medical Research": ("medical research", "clinical trial", "biomedical research", "oncology", "nuclear medicine"),
    "Healthcare Administration": ("healthcare administration", "hospital management", "health administration"),
    "Medical Laboratory Technology": ("medical laboratory", "mlt", "pathology", "lab technician", "diagnostic lab"),
    "Nutrition & Dietetics": ("nutrition", "dietetics", "dietitian", "nutritionist"),
    "Physiotherapy": ("physiotherapy", "physiotherapist", "physical therapy", "rehabilitation"),
    "Biotechnology": ("biotechnology", "biotech", "molecular biology", "genetics", "microbiology"),
    "Health Informatics": ("health informatics", "electronic health record", "ehr", "medical coding"),
    # 8. Education & Research
    "Teaching & Academic Support": ("teaching intern", "teaching assistant", "tutor", "academic support", "lecturer"),
    "Curriculum Development": ("curriculum", "syllabus", "instructional design", "lesson planning"),
    "Educational Technology": ("edtech", "educational technology", "e-learning", "lms", "online learning"),
    "Academic Research": ("academic research", "faculty research", "scholar", "university research"),
    "Scientific Research": ("scientific research", "lab research", "botany", "zoology", "chemistry", "physics", "suparco"),
    "Environmental Research": ("environmental", "forestry", "aquaculture", "fisheries", "climate", "ecology", "wildlife", "conservation"),
    "Research Assistant": ("research assistant", "research associate", "research fellow", "research intern"),
    "Educational Administration": ("educational administration", "school admin", "academic coordinator", "admissions"),
    "Special Education": ("special education", "inclusive education", "speech therapy"),
    "Training & Development": ("training & development", "vocational training", "navttc", "tevta", "corporate trainer"),
    "Library & Information Science": ("library", "librarian", "information science", "archivist", "cataloging"),
}

INTERNSHIP_POSITIVE_TERMS: tuple[str, ...] = (
    "intern",
    "internship",
    "internships",
    "internee",
    "internees",
    "trainee",
    "trainees",
    "apprentice",
    "apprenticeship",
    "graduate program",
    "development fellow",
    "junior",
    "fresh graduate",
    "management trainee",
    "mto",
    "residency",
    "fcps",
    "mcps",
    "research assistant",
)

NON_INTERNSHIP_EXCLUDE_TERMS: tuple[str, ...] = (
    "senior",
    "director",
    "chief executive",
    "ceo",
    "head of",
    "principal",
    "vice president",
    "5+ years",
    "7+ years",
    "8-10 years",
    "10+ years",
    "driver",
    "security guard",
    "cleaner",
    "house maid",
    "chinese cook",
    "naib qasid",
    "sweeper",
    "chowkidar",
    "sanitary worker",
)

_DEADLINE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"apply\s+by\s+(\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})", re.IGNORECASE),
    re.compile(
        r"(?:last\s+date(?:\s+to\s+apply)?|expected\s+last\s+date|closing\s+date)\s*[:\-]?\s*(\d{1,2}\s+[A-Za-z]{3,9},?\s+\d{4})",
        re.IGNORECASE,
    ),
)


def _contains_keyword(haystack: str, keyword: str) -> bool:
    kw = keyword.strip().lower()
    if not kw:
        return False
    if len(kw) <= 3:
        return bool(re.search(rf"\b{re.escape(kw)}\b", haystack))
    return kw in haystack


OTHER_MAJOR_CITIES: tuple[str, ...] = (
    "karachi",
    "rawalpindi",
    "faisalabad",
    "multan",
    "sialkot",
    "gujranwala",
    "quetta",
    "hyderabad",
    "abbottabad",
    "gilgit",
    "bahawalpur",
    "sargodha",
    "muzaffargarh",
    "sukkur",
    "mardan",
    "swat",
    "charsadda",
)


def title_targets_other_city(
    title_text: str, selected_cities: list[str] | None = None
) -> bool:
    """Return True if the title explicitly names a non-selected Pakistani city."""
    allowed = selected_cities or list(ALLOWED_CITIES)
    title_lower = (title_text or "").lower()
    title_has_selected = any(
        re.search(rf"\b{re.escape(city.lower())}\b", title_lower) for city in allowed
    )
    if title_has_selected:
        return False
    return any(
        re.search(rf"\b{re.escape(other)}\b", title_lower)
        for other in OTHER_MAJOR_CITIES
    )


def detect_matching_city(
    location_text: str,
    title_text: str = "",
    description_text: str = "",
    selected_cities: list[str] | None = None,
) -> str | None:
    """Return canonical city name if listing explicitly matches one of selected_cities."""
    allowed = selected_cities or list(ALLOWED_CITIES)
    loc_lower = (location_text or "").lower()
    combined_lower = f"{location_text} {title_text} {description_text}".lower()

    if title_targets_other_city(title_text, allowed):
        return None

    for city in allowed:
        if re.search(rf"\b{re.escape(city.lower())}\b", loc_lower):
            return city

    for city in allowed:
        if re.search(rf"\b{re.escape(city.lower())}\b", combined_lower):
            return city

    return None


def is_internship_listing(
    title: str, description: str = "", from_internship_section: bool = False
) -> bool:
    """Verify posting is an internship/trainee/apprenticeship role and exclude senior jobs."""
    title_lower = (title or "").lower()
    combined = f"{title_lower} {(description or '').lower()}"

    has_explicit_intern = any(
        _contains_keyword(title_lower, term)
        for term in (
            "intern",
            "internship",
            "internships",
            "internee",
            "internees",
            "trainee",
            "trainees",
            "apprentice",
            "apprenticeship",
            "mto",
            "residency",
        )
    )
    if not has_explicit_intern and any(
        _contains_keyword(combined, bad) for bad in NON_INTERNSHIP_EXCLUDE_TERMS
    ):
        return False

    if from_internship_section:
        return True

    return any(_contains_keyword(combined, term) for term in INTERNSHIP_POSITIVE_TERMS)


def match_subcategories(
    text: str, selected_subcategories: list[str], title: str = ""
) -> list[str]:
    """Match selected subcategories strictly against title and description."""
    title_lower = (title or "").lower()
    lowered = f"{title_lower} {(text or '').lower()}"

    is_non_tech_title = any(m in title_lower for m in NON_TECH_TITLE_MARKERS) and not any(
        t in title_lower for t in TECH_ROLE_TITLE_MARKERS
    )

    matched: list[str] = []
    for sub in selected_subcategories:
        if sub in TECHNICAL_SUBCATEGORIES and is_non_tech_title:
            # Do not classify a Content Writing / Marketing role as Software or AI
            # unless the title itself explicitly contains a technical role term.
            continue

        keywords = SUBCATEGORY_KEYWORDS.get(sub, ())
        if any(_contains_keyword(lowered, kw) for kw in keywords):
            matched.append(sub)
    return matched


def parse_deadline_date(text: str) -> tuple[str | None, bool]:
    """Extract application deadline text and indicate whether it has already passed."""
    if not text:
        return None, False

    for pattern in _DEADLINE_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        raw_date = " ".join(match.group(1).replace(",", "").split())
        for fmt in ("%d %b %Y", "%d %B %Y"):
            try:
                parsed_date: date = datetime.strptime(raw_date, fmt).date()
                today = datetime.now(timezone.utc).date()
                return raw_date, parsed_date < today
            except ValueError:
                continue
        return raw_date, False
    return None, False


def expand_categories_to_subcategories(categories: list[str]) -> list[str]:
    """Return all subcategories belonging to the provided main categories."""
    expanded: list[str] = []
    for cat in categories:
        for sub in CATEGORY_SUBCATEGORIES.get(cat, ()):
            if sub not in expanded:
                expanded.append(sub)
    return expanded
