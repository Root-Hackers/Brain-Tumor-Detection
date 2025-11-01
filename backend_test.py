import requests
import sys
import json
import base64
from datetime import datetime

class NeuroAIAPITester:
    def __init__(self, base_url="https://meddx-neuro.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.lab_token = None
        self.doctor_token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        self.test_results.append({
            "test": name,
            "status": "PASSED" if success else "FAILED",
            "details": details
        })
        return success

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        default_headers = {'Content-Type': 'application/json'}
        if headers:
            default_headers.update(headers)

        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=default_headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=default_headers, timeout=30)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=default_headers, timeout=30)

            success = response.status_code == expected_status
            details = f"Status: {response.status_code}"
            
            if success:
                try:
                    response_data = response.json()
                    details += f", Response: {json.dumps(response_data, indent=2)[:200]}..."
                except:
                    details += f", Response: {response.text[:200]}..."
            else:
                details += f", Expected: {expected_status}, Response: {response.text[:200]}..."

            return self.log_test(name, success, details), response.json() if success else {}

        except Exception as e:
            return self.log_test(name, False, f"Error: {str(e)}"), {}

    def test_lab_technician_login(self):
        """Test lab technician login"""
        success, response = self.run_test(
            "Lab Technician Login",
            "POST",
            "auth/login",
            200,
            data={
                "email": "lab@neuroai.com",
                "password": "lab123",
                "role": "lab_technician"
            }
        )
        if success and 'access_token' in response:
            self.lab_token = response['access_token']
            print(f"   Lab Token obtained: {self.lab_token[:20]}...")
            return True
        return False

    def test_doctor_login(self):
        """Test doctor login"""
        success, response = self.run_test(
            "Doctor Login",
            "POST",
            "auth/login",
            200,
            data={
                "email": "dr.patel@neuroai.com",
                "password": "doctor123",
                "role": "doctor"
            }
        )
        if success and 'access_token' in response:
            self.doctor_token = response['access_token']
            print(f"   Doctor Token obtained: {self.doctor_token[:20]}...")
            return True
        return False

    def test_invalid_login(self):
        """Test invalid login credentials"""
        success, _ = self.run_test(
            "Invalid Login Credentials",
            "POST",
            "auth/login",
            401,
            data={
                "email": "invalid@test.com",
                "password": "wrongpass",
                "role": "doctor"
            }
        )
        return success

    def test_get_doctors(self):
        """Test getting doctors list"""
        if not self.lab_token:
            return self.log_test("Get Doctors List", False, "No lab token available")
        
        success, response = self.run_test(
            "Get Doctors List",
            "GET",
            "doctors",
            200,
            headers={'Authorization': f'Bearer {self.lab_token}'}
        )
        
        if success and isinstance(response, list) and len(response) > 0:
            print(f"   Found {len(response)} doctors")
            return True
        return self.log_test("Get Doctors List - Validation", False, "No doctors found or invalid response")

    def create_sample_mri_image(self):
        """Create a sample base64 encoded image for testing"""
        # Create a simple 1x1 pixel PNG image in base64
        sample_image = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
        return sample_image

    def test_create_report(self):
        """Test creating a patient report"""
        if not self.lab_token:
            return self.log_test("Create Patient Report", False, "No lab token available")
        
        # First get a doctor ID
        success, doctors = self.run_test(
            "Get Doctors for Report Creation",
            "GET",
            "doctors",
            200,
            headers={'Authorization': f'Bearer {self.lab_token}'}
        )
        
        if not success or not doctors:
            return self.log_test("Create Patient Report", False, "Could not get doctors list")
        
        doctor_id = doctors[0]['id']
        sample_image = self.create_sample_mri_image()
        
        success, response = self.run_test(
            "Create Patient Report",
            "POST",
            "reports",
            200,
            data={
                "patient_name": "Test Patient",
                "age": 45,
                "gender": "Male",
                "referring_doctor_id": doctor_id,
                "mri_image": sample_image
            },
            headers={'Authorization': f'Bearer {self.lab_token}'}
        )
        
        if success and 'id' in response:
            self.test_report_id = response['id']
            print(f"   Created report with ID: {self.test_report_id}")
            return True
        return False

    def test_get_reports_as_doctor(self):
        """Test getting reports as doctor"""
        if not self.doctor_token:
            return self.log_test("Get Reports as Doctor", False, "No doctor token available")
        
        success, response = self.run_test(
            "Get Reports as Doctor",
            "GET",
            "reports",
            200,
            headers={'Authorization': f'Bearer {self.doctor_token}'}
        )
        
        if success and isinstance(response, list):
            print(f"   Found {len(response)} reports for doctor")
            return True
        return False

    def test_get_single_report(self):
        """Test getting a single report"""
        if not self.doctor_token or not hasattr(self, 'test_report_id'):
            return self.log_test("Get Single Report", False, "No doctor token or report ID available")
        
        success, response = self.run_test(
            "Get Single Report",
            "GET",
            f"reports/{self.test_report_id}",
            200,
            headers={'Authorization': f'Bearer {self.doctor_token}'}
        )
        
        if success and 'ai_prediction' in response:
            print(f"   Report contains AI prediction: {response['ai_prediction']['classification']}")
            return True
        return False

    def test_mark_report_reviewed(self):
        """Test marking report as reviewed"""
        if not self.doctor_token or not hasattr(self, 'test_report_id'):
            return self.log_test("Mark Report as Reviewed", False, "No doctor token or report ID available")
        
        success, response = self.run_test(
            "Mark Report as Reviewed",
            "PUT",
            f"reports/{self.test_report_id}/review",
            200,
            data={},
            headers={'Authorization': f'Bearer {self.doctor_token}'}
        )
        return success

    def test_unauthorized_access(self):
        """Test unauthorized access to protected endpoints"""
        success, _ = self.run_test(
            "Unauthorized Access to Reports",
            "GET",
            "reports",
            401
        )
        return success

    def test_role_based_access(self):
        """Test role-based access control"""
        if not self.doctor_token:
            return self.log_test("Role-based Access Control", False, "No doctor token available")
        
        # Doctor trying to create report (should fail)
        success, _ = self.run_test(
            "Doctor Creating Report (Should Fail)",
            "POST",
            "reports",
            403,
            data={
                "patient_name": "Test Patient",
                "age": 30,
                "gender": "Female",
                "referring_doctor_id": "test-id",
                "mri_image": self.create_sample_mri_image()
            },
            headers={'Authorization': f'Bearer {self.doctor_token}'}
        )
        return success

def main():
    print("🧠 NeuroAI Diagnostics Backend API Testing")
    print("=" * 50)
    
    tester = NeuroAIAPITester()
    
    # Authentication Tests
    print("\n📋 AUTHENTICATION TESTS")
    print("-" * 30)
    lab_login_success = tester.test_lab_technician_login()
    doctor_login_success = tester.test_doctor_login()
    tester.test_invalid_login()
    
    # Authorization Tests
    print("\n🔒 AUTHORIZATION TESTS")
    print("-" * 30)
    tester.test_unauthorized_access()
    
    # Core Functionality Tests
    if lab_login_success:
        print("\n🏥 LAB TECHNICIAN WORKFLOW TESTS")
        print("-" * 30)
        tester.test_get_doctors()
        tester.test_create_report()
    
    if doctor_login_success:
        print("\n👨‍⚕️ DOCTOR WORKFLOW TESTS")
        print("-" * 30)
        tester.test_get_reports_as_doctor()
        tester.test_get_single_report()
        tester.test_mark_report_reviewed()
        tester.test_role_based_access()
    
    # Print Summary
    print("\n" + "=" * 50)
    print(f"📊 TEST SUMMARY")
    print(f"Tests Run: {tester.tests_run}")
    print(f"Tests Passed: {tester.tests_passed}")
    print(f"Tests Failed: {tester.tests_run - tester.tests_passed}")
    print(f"Success Rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    # Print Failed Tests
    failed_tests = [result for result in tester.test_results if result['status'] == 'FAILED']
    if failed_tests:
        print(f"\n❌ FAILED TESTS:")
        for test in failed_tests:
            print(f"   - {test['test']}: {test['details']}")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())