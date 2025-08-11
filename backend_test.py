import requests
import sys
import json
from datetime import datetime

class JobScraperAPITester:
    def __init__(self, base_url="https://0ea3aeda-8e84-43e3-9d98-ab0fdf3cffee.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}" if endpoint else self.base_url
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=30)

            print(f"   Status Code: {response.status_code}")
            
            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response preview: {str(response_data)[:200]}...")
                    return True, response_data
                except:
                    return True, response.text
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        return self.run_test(
            "Root API Endpoint",
            "GET",
            "",
            200
        )

    def test_search_jobs_basic(self):
        """Test basic job search"""
        return self.run_test(
            "Search Jobs - Basic",
            "POST",
            "search-jobs",
            200,
            data={
                "job_title": "Program Manager",
                "location": "United States",
                "num_pages": 1
            }
        )

    def test_search_jobs_with_filters(self):
        """Test job search with filters"""
        return self.run_test(
            "Search Jobs - With Filters",
            "POST",
            "search-jobs",
            200,
            data={
                "job_title": "Software Engineer",
                "location": "California",
                "experience_level": "mid",
                "employment_type": "FULLTIME",
                "num_pages": 1
            }
        )

    def test_search_jobs_empty_title(self):
        """Test job search with empty title"""
        return self.run_test(
            "Search Jobs - Empty Title",
            "POST",
            "search-jobs",
            422,  # Should return validation error
            data={
                "job_title": "",
                "location": "United States",
                "num_pages": 1
            }
        )

    def test_database_stats(self):
        """Test database stats endpoint"""
        return self.run_test(
            "Database Stats",
            "GET",
            "database-stats",
            200
        )

    def test_database_jobs(self):
        """Test database jobs endpoint"""
        return self.run_test(
            "Database Jobs - Default",
            "GET",
            "database-jobs",
            200
        )

    def test_database_jobs_with_params(self):
        """Test database jobs with parameters"""
        return self.run_test(
            "Database Jobs - With Parameters",
            "GET",
            "database-jobs",
            200,
            params={
                "skip": 0,
                "limit": 5,
                "experience_level": "mid"
            }
        )

    def test_populate_database(self):
        """Test database population endpoint"""
        return self.run_test(
            "Populate Database",
            "POST",
            "populate-database",
            200
        )

    def validate_job_structure(self, job_data):
        """Validate job data structure"""
        required_fields = ['id', 'job_id', 'job_title', 'employer_name', 'job_apply_link']
        for field in required_fields:
            if field not in job_data:
                print(f"   ⚠️  Missing required field: {field}")
                return False
        return True

    def validate_search_response(self, response_data):
        """Validate search response structure"""
        required_fields = ['jobs', 'total_jobs', 'page', 'per_page']
        for field in required_fields:
            if field not in response_data:
                print(f"   ⚠️  Missing required field in response: {field}")
                return False
        
        if response_data['jobs']:
            # Validate first job structure
            return self.validate_job_structure(response_data['jobs'][0])
        return True

def main():
    print("🚀 Starting Job Scraper API Tests")
    print("=" * 50)
    
    # Setup
    tester = JobScraperAPITester()

    # Run basic connectivity tests
    print("\n📡 CONNECTIVITY TESTS")
    print("-" * 30)
    
    success, response = tester.test_root_endpoint()
    if not success:
        print("❌ Root endpoint failed, stopping tests")
        return 1

    # Test database endpoints
    print("\n💾 DATABASE TESTS")
    print("-" * 30)
    
    tester.test_database_stats()
    tester.test_database_jobs()
    tester.test_database_jobs_with_params()

    # Test job search functionality
    print("\n🔍 JOB SEARCH TESTS")
    print("-" * 30)
    
    success, search_response = tester.test_search_jobs_basic()
    if success and search_response:
        print("   📊 Validating search response structure...")
        if tester.validate_search_response(search_response):
            print("   ✅ Search response structure is valid")
        else:
            print("   ⚠️  Search response structure has issues")

    tester.test_search_jobs_with_filters()
    tester.test_search_jobs_empty_title()

    # Test database population (this starts a background task)
    print("\n🔄 DATABASE POPULATION TESTS")
    print("-" * 30)
    
    tester.test_populate_database()

    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 FINAL RESULTS")
    print(f"Tests passed: {tester.tests_passed}/{tester.tests_run}")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"⚠️  {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())