#!/usr/bin/env python3
import json
import requests
from bs4 import BeautifulSoup


def fetch_nextjs_data(url='https://learn.deeplearning.ai/'):
    """
    Fetch the page and extract __NEXT_DATA__ using requests + BeautifulSoup.
    This works because Next.js embeds the initial data in the HTML.
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
    }
    
    print(f"Fetching {url}...")
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    
    print(f"Status: {response.status_code}, Size: {len(response.content)} bytes")
    
    # Parse HTML
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # Find __NEXT_DATA__ script tag
    script = soup.find('script', id='__NEXT_DATA__')
    
    if script:
        next_data = json.loads(script.string)
        print("Successfully extracted __NEXT_DATA__")
        return next_data
    else:
        print("__NEXT_DATA__ not found. The site may not be using Next.js or may require JavaScript.")
        return None


def fetch_all_course_pages():
    """
    Fetch data from multiple pages to get complete course list.
    """
    pages = [
        'https://learn.deeplearning.ai/',
        # Add more pages if needed
    ]
    
    all_data = []
    for url in pages:
        try:
            data = fetch_nextjs_data(url)
            if data:
                all_data.append({'url': url, 'data': data})
        except Exception as e:
            print(f"Error fetching {url}: {e}")
    
    return all_data


def main():
    print("="*60)
    print("DeepLearning.AI Course Fetcher (No Browser Required)")
    print("="*60 + "\n")
    
    # Fetch the data
    next_data = fetch_nextjs_data()
    
    if not next_data:
        print("\nFailed to fetch data. Try the Playwright/Selenium methods instead.")
        return
    
    # Save raw data
    output_file = 'deeplearning_courses.json'
    with open(output_file, 'w') as f:
        json.dump(next_data, f, indent=2)
    print(f"\nSaved raw data to {output_file}")
    
    # Parse and display summary
    try:
        from parse_courses import parse_deeplearning_json, print_course_summary, export_to_csv
        
        courses = parse_deeplearning_json(next_data)
        print(f"\nSuccessfully parsed {len(courses)} courses!")
        
        # Export to CSV
        export_to_csv(courses, 'deeplearning_courses.csv')
        
        # Print summary
        print_course_summary(courses)
        
    except ImportError:
        print("\nNote: parse_courses.py not found in the same directory.")
        print("Copy it to use the parsing functionality.")
        
        # Basic extraction without the parser
        queries = next_data.get('pageProps', {}).get('trpcState', {}).get('json', {}).get('queries', [])
        course_count = 0
        for q in queries:
            hits = q.get('state', {}).get('data', {}).get('hits', [])
            courses_list = q.get('state', {}).get('data', {}).get('courses', [])
            course_count += len(hits) + len(courses_list)
        print(f"\nFound approximately {course_count} course entries in the data.")


if __name__ == "__main__":
    main()