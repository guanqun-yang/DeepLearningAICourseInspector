#!/usr/bin/env python3
import json
from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class CoursePartner:
    title: str
    logo: str


@dataclass
class Course:
    course_id: Optional[int]
    specialization_id: Optional[int]
    name: str
    slug: str
    description: Optional[str]
    course_type: str  # 'short_course', 'course', 'specialization'
    level: Optional[str]
    topics: list[str]
    partners: list[CoursePartner]
    released_at: Optional[datetime]
    video_thumbnail: Optional[str]
    marketing_slug: Optional[str]
    maintenance_mode: bool
    
    def __str__(self):
        partners_str = ", ".join(p.title for p in self.partners) if self.partners else "N/A"
        return f"{self.name} ({self.course_type}) - {self.level or 'N/A'} - Partners: {partners_str}"


def parse_course(hit: dict) -> Course:
    """Parse a single course/curriculum item from the JSON data."""
    wp_data = hit.get("wpData", {}) or {}
    
    # Parse partners
    partners = []
    if wp_data.get("coursePartner"):
        for p in wp_data["coursePartner"]:
            partners.append(CoursePartner(
                title=p.get("title", ""),
                logo=p.get("logo", "")
            ))
    
    # Parse release date
    released_at = None
    if hit.get("releasedAt"):
        try:
            released_at = datetime.fromisoformat(hit["releasedAt"].replace("+00:00", "+00:00"))
        except:
            pass
    
    return Course(
        course_id=hit.get("courseId"),
        specialization_id=hit.get("specializationId"),
        name=hit.get("name", wp_data.get("courseName", "")),
        slug=hit.get("slug", ""),
        description=hit.get("description") or wp_data.get("courseDescription"),
        course_type=hit.get("type", ""),
        level=wp_data.get("courseLevel"),
        topics=wp_data.get("courseTopic", []) or [],
        partners=partners,
        released_at=released_at,
        video_thumbnail=wp_data.get("videoThumbnail"),
        marketing_slug=wp_data.get("marketingSlug"),
        maintenance_mode=hit.get("maintenanceMode", False)
    )


def parse_deeplearning_json(json_data: dict) -> list[Course]:
    """
    Parse the full JSON structure from DeepLearning.AI.
    
    The JSON has a nested structure:
    - pageProps.trpcState.json.queries[] contains different query results
    - Each query has state.data which may contain:
      - 'hits': list of courses (from searchCurriculums queries)
      - 'courses': list of courses (from allCurriculums query)
    """
    courses = {}  # Use dict to deduplicate by slug
    
    # Handle both structure variations (direct pageProps or nested in props)
    page_props = json_data.get("pageProps")
    if not page_props:
        page_props = json_data.get("props", {}).get("pageProps", {})
        
    queries = page_props.get("trpcState", {}).get("json", {}).get("queries", [])
    
    for query in queries:
        query_key = query.get("queryKey", [])
        state_data = query.get("state", {}).get("data", {})
        
        # Skip non-course queries (like auth providers)
        if not query_key or len(query_key) < 2:
            continue
            
        query_type = query_key[0] if isinstance(query_key[0], str) else query_key[0][0] if query_key[0] else ""
        
        if query_type != "course":
            continue
        
        # Handle different data structures
        hits = state_data.get("hits", [])
        course_list = state_data.get("courses", [])
        
        # Parse hits (from search queries)
        for hit in hits:
            course = parse_course(hit)
            if course.slug and course.slug not in courses:
                courses[course.slug] = course
        
        # Parse courses (from allCurriculums query)
        for course_item in course_list:
            course = parse_course(course_item)
            if course.slug and course.slug not in courses:
                courses[course.slug] = course
    
    return list(courses.values())


def load_and_parse(filepath: str) -> list[Course]:
    """Load JSON from file and parse courses."""
    with open(filepath, 'r') as f:
        data = json.load(f)
    return parse_deeplearning_json(data)


def print_course_summary(courses: list[Course]):
    """Print a summary of parsed courses."""
    print(f"\n{'='*80}")
    print(f"DEEPLEARNING.AI COURSE CATALOG SUMMARY")
    print(f"{'='*80}\n")
    
    # Count by type
    type_counts = {}
    for c in courses:
        type_counts[c.course_type] = type_counts.get(c.course_type, 0) + 1
    
    print("Course Types:")
    for t, count in sorted(type_counts.items()):
        print(f"  - {t}: {count}")
    
    # Count by level
    level_counts = {}
    for c in courses:
        level = c.level or "Unknown"
        level_counts[level] = level_counts.get(level, 0) + 1
    
    print("\nCourse Levels:")
    for level, count in sorted(level_counts.items()):
        print(f"  - {level}: {count}")
    
    # Count by topic (top 15)
    topic_counts = {}
    for c in courses:
        for topic in c.topics:
            topic_counts[topic] = topic_counts.get(topic, 0) + 1
    
    print("\nTop 15 Topics:")
    for topic, count in sorted(topic_counts.items(), key=lambda x: -x[1])[:15]:
        print(f"  - {topic}: {count}")
    
    # Count by partner (top 10)
    partner_counts = {}
    for c in courses:
        for p in c.partners:
            partner_counts[p.title] = partner_counts.get(p.title, 0) + 1
    
    print("\nTop 10 Partners:")
    for partner, count in sorted(partner_counts.items(), key=lambda x: -x[1])[:10]:
        print(f"  - {partner}: {count}")
    
    # Recent courses
    print("\n10 Most Recent Courses:")
    recent = sorted([c for c in courses if c.released_at], 
                    key=lambda x: x.released_at, reverse=True)[:10]
    for c in recent:
        date_str = c.released_at.strftime("%Y-%m-%d") if c.released_at else "N/A"
        print(f"  - [{date_str}] {c.name} ({c.course_type})")
    
    print(f"\n{'='*80}")
    print(f"Total unique courses: {len(courses)}")
    print(f"{'='*80}\n")


def export_to_csv(courses: list[Course], filepath: str):
    """Export courses to CSV file."""
    import csv
    
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'Name', 'Slug', 'Type', 'Level', 'Description', 
            'Topics', 'Partners', 'Released At', 'Course ID', 
            'Specialization ID', 'Marketing Slug', 'Maintenance Mode'
        ])
        
        for c in sorted(courses, key=lambda x: x.name):
            writer.writerow([
                c.name,
                c.slug,
                c.course_type,
                c.level or '',
                c.description or '',
                '; '.join(c.topics),
                '; '.join(p.title for p in c.partners),
                c.released_at.isoformat() if c.released_at else '',
                c.course_id or '',
                c.specialization_id or '',
                c.marketing_slug or '',
                c.maintenance_mode
            ])
    
    print(f"Exported {len(courses)} courses to {filepath}")


def export_to_json(courses: list[Course], filepath: str):
    """Export courses to a simplified JSON file."""
    data = []
    for c in sorted(courses, key=lambda x: x.name):
        data.append({
            'name': c.name,
            'slug': c.slug,
            'type': c.course_type,
            'level': c.level,
            'description': c.description,
            'topics': c.topics,
            'partners': [{'title': p.title, 'logo': p.logo} for p in c.partners],
            'released_at': c.released_at.isoformat() if c.released_at else None,
            'course_id': c.course_id,
            'specialization_id': c.specialization_id,
            'marketing_slug': c.marketing_slug,
            'maintenance_mode': c.maintenance_mode,
            'url': f"https://learn.deeplearning.ai/courses/{c.slug}" if c.slug else None
        })
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"Exported {len(courses)} courses to {filepath}")


# Example usage with inline JSON data
if __name__ == "__main__":
    # You can either:
    # 1. Load from file: courses = load_and_parse("index.json")
    # 2. Parse from dict: courses = parse_deeplearning_json(your_dict)
    
    # Demo with sample structure
    sample_json = '''
    {
        "pageProps": {
            "trpcState": {
                "json": {
                    "queries": []
                }
            }
        }
    }
    '''
    
    print("DeepLearning.AI Course Parser")
    print("-" * 40)
    print("\nUsage:")
    print("  from parse_courses import load_and_parse, print_course_summary")
    print("  courses = load_and_parse('index.json')")
    print("  print_course_summary(courses)")
    print("\nOr to export:")
    print("  from parse_courses import export_to_csv, export_to_json")
    print("  export_to_csv(courses, 'courses.csv')")
    print("  export_to_json(courses, 'courses.json')")