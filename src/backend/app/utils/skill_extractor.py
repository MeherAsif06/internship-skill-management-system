"""Identify potential technical skills mentioned in internship descriptions."""

import re

SKILL_ALIASES: dict[str, list[str]] = {
    "Python": ["python", "python3"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript", "ts"],
    "C": ["c language"],
    "C++": ["c++"],
    "C#": ["c#"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "React": ["react", "react.js", "reactjs"],
    "Angular": ["angular"],
    "Vue.js": ["vue", "vue.js"],
    "Node.js": ["node.js", "nodejs"],
    "FastAPI": ["fastapi"],
    "Django": ["django"],
    "Flask": ["flask"],
    "SQL": ["sql"],
    "SQLAlchemy": ["sqlalchemy"],
    "MySQL": ["mysql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "MongoDB": ["mongodb"],
    "SQLite": ["sqlite"],
    "REST API": ["rest api", "restful api", "rest apis"],
    "Git": ["git", "github", "gitlab"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Linux": ["linux"],
    "Machine Learning": ["machine learning", "ml"],
    "Deep Learning": ["deep learning"],
    "Artificial Intelligence": ["artificial intelligence", "ai"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Scikit-learn": ["scikit-learn", "sklearn"],
    "Data Analysis": ["data analysis", "data analytics"],
    "Data Science": ["data science"],
    "Java Spring": ["spring boot", "spring framework"],
    "ASP.NET": ["asp.net"],
    ".NET": [".net"],
    "PHP": ["php"],
    "Laravel": ["laravel"],
    "Figma": ["figma"],
    "AWS": ["aws", "amazon web services"],
    "Azure": ["microsoft azure", "azure"],
}


def extract_skills(description: str | None) -> list[str]:
    """Identify unique technical skills in an internship description."""
    if not description:
        return []

    text = re.sub(r"\s+", " ", description).strip()
    if not text:
        return []

    found = []

    for canonical_name, aliases in SKILL_ALIASES.items():
        for alias in aliases:
            pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"
            match = re.search(pattern, text, flags=re.IGNORECASE)

            if match:
                found.append((match.start(), canonical_name))
                break

    found.sort(key=lambda item: item[0])

    return list(dict.fromkeys(name for _, name in found))
