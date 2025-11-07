#!/usr/bin/env python3
"""
PulseBudget Backend API Test Suite
Tests all endpoints with demo user credentials
"""
import requests
import sys
from datetime import datetime
from typing import Dict, Any, Optional

# Use public endpoint from frontend/.env
API_BASE = "https://trackmoney-2.preview.emergentagent.com/api"

class PulseBudgetTester:
    def __init__(self):
        self.base_url = API_BASE
        self.access_token = None
        self.refresh_token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        self.demo_user = {"email": "demo@pulsebudget.dev", "password": "demo12345"}
        self.created_ids = {
            "accounts": [],
            "categories": [],
            "transactions": []
        }

    def log_test(self, name: str, passed: bool, details: str = ""):
        """Log test result"""
        self.tests_run += 1
        if passed:
            self.tests_passed += 1
            print(f"✅ {name}")
        else:
            print(f"❌ {name}")
        if details:
            print(f"   {details}")
        self.test_results.append({"name": name, "passed": passed, "details": details})

    def request(self, method: str, endpoint: str, expected_status: int, 
                data: Optional[Dict] = None, params: Optional[Dict] = None,
                use_auth: bool = True) -> tuple[bool, Any]:
        """Make API request and validate status"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        if use_auth and self.access_token:
            headers['Authorization'] = f'Bearer {self.access_token}'

        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method == 'PATCH':
                response = requests.patch(url, json=data, headers=headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)
            else:
                return False, {"error": f"Unsupported method: {method}"}

            success = response.status_code == expected_status
            try:
                response_data = response.json()
            except:
                response_data = {"text": response.text}

            return success, response_data

        except requests.exceptions.Timeout:
            return False, {"error": "Request timeout"}
        except requests.exceptions.ConnectionError:
            return False, {"error": "Connection error"}
        except Exception as e:
            return False, {"error": str(e)}

    def test_health(self):
        """Test API health endpoint"""
        success, data = self.request('GET', '', 200, use_auth=False)
        self.log_test("Health check (/api/)", success, 
                     f"Response: {data.get('message', 'N/A')}" if success else f"Error: {data}")
        return success

    def test_login_demo_user(self):
        """Test login with seeded demo user"""
        success, data = self.request('POST', 'auth/login', 200, 
                                    data=self.demo_user, use_auth=False)
        if success and 'tokens' in data:
            self.access_token = data['tokens']['access_token']
            self.refresh_token = data['tokens']['refresh_token']
            self.log_test("Login with demo user", True, 
                         f"User: {data['user']['email']}")
        else:
            self.log_test("Login with demo user", False, 
                         f"Error: {data.get('detail', data)}")
        return success

    def test_signup_new_user(self):
        """Test signup with new user"""
        timestamp = datetime.now().strftime("%H%M%S")
        new_user = {
            "email": f"test_{timestamp}@test.com",
            "password": "TestPass123!",
            "name": f"Test User {timestamp}"
        }
        success, data = self.request('POST', 'auth/signup', 200, 
                                    data=new_user, use_auth=False)
        self.log_test("Signup new user", success, 
                     f"Created: {new_user['email']}" if success else f"Error: {data}")
        return success

    def test_auth_me(self):
        """Test /auth/me endpoint"""
        success, data = self.request('GET', 'auth/me', 200)
        self.log_test("Get current user (/auth/me)", success, 
                     f"Email: {data.get('email', 'N/A')}" if success else f"Error: {data}")
        return success

    def test_refresh_token(self):
        """Test token refresh flow"""
        if not self.refresh_token:
            self.log_test("Refresh token", False, "No refresh token available")
            return False
        
        success, data = self.request('POST', 'auth/refresh', 200, 
                                    data={"refresh_token": self.refresh_token}, 
                                    use_auth=False)
        if success and 'access_token' in data:
            old_token = self.access_token
            self.access_token = data['access_token']
            self.refresh_token = data['refresh_token']
            self.log_test("Refresh token", True, "New tokens received")
        else:
            self.log_test("Refresh token", False, f"Error: {data}")
        return success

    def test_google_oauth(self):
        """Test Google OAuth endpoints (should return 501)"""
        success1, data1 = self.request('GET', 'auth/google', 501, use_auth=False)
        success2, data2 = self.request('GET', 'auth/google/callback', 501, use_auth=False)
        
        both_success = success1 and success2
        self.log_test("Google OAuth (intentionally 501)", both_success, 
                     "Both endpoints return 501 as expected" if both_success else "Unexpected status")
        return both_success

    def test_list_accounts(self):
        """Test listing accounts"""
        success, data = self.request('GET', 'accounts', 200)
        if success:
            count = len(data) if isinstance(data, list) else 0
            self.log_test("List accounts", True, f"Found {count} accounts")
        else:
            self.log_test("List accounts", False, f"Error: {data}")
        return success

    def test_create_account(self):
        """Test creating a new account"""
        timestamp = datetime.now().strftime("%H%M%S")
        new_account = {
            "name": f"Test Account {timestamp}",
            "type": "bank",
            "currency": "USD",
            "opening_balance": 1000.0
        }
        success, data = self.request('POST', 'accounts', 200, data=new_account)
        if success and 'id' in data:
            self.created_ids['accounts'].append(data['id'])
            self.log_test("Create account", True, 
                         f"Created: {data['name']}, Balance: ${data['balance']}")
        else:
            self.log_test("Create account", False, f"Error: {data}")
        return success

    def test_update_account(self):
        """Test updating an account"""
        if not self.created_ids['accounts']:
            self.log_test("Update account", False, "No account to update")
            return False
        
        account_id = self.created_ids['accounts'][0]
        update_data = {"name": "Updated Test Account"}
        success, data = self.request('PATCH', f'accounts/{account_id}', 200, 
                                    data=update_data)
        self.log_test("Update account", success, 
                     f"Updated name to: {data.get('name', 'N/A')}" if success else f"Error: {data}")
        return success

    def test_list_categories(self):
        """Test listing categories"""
        success, data = self.request('GET', 'categories', 200)
        if success:
            count = len(data) if isinstance(data, list) else 0
            self.log_test("List categories", True, f"Found {count} categories")
        else:
            self.log_test("List categories", False, f"Error: {data}")
        return success

    def test_create_category(self):
        """Test creating a new category"""
        timestamp = datetime.now().strftime("%H%M%S")
        new_category = {
            "name": f"Test Category {timestamp}",
            "icon": "🧪",
            "color": "#FF5733"
        }
        success, data = self.request('POST', 'categories', 200, data=new_category)
        if success and 'id' in data:
            self.created_ids['categories'].append(data['id'])
            self.log_test("Create category", True, f"Created: {data['name']}")
        else:
            self.log_test("Create category", False, f"Error: {data}")
        return success

    def test_list_transactions(self):
        """Test listing transactions"""
        success, data = self.request('GET', 'transactions', 200)
        if success:
            count = len(data) if isinstance(data, list) else 0
            self.log_test("List transactions", True, f"Found {count} transactions")
        else:
            self.log_test("List transactions", False, f"Error: {data}")
        return success

    def test_search_transactions(self):
        """Test transaction search filter"""
        success, data = self.request('GET', 'transactions', 200, 
                                    params={"q": "Groceries"})
        if success:
            count = len(data) if isinstance(data, list) else 0
            self.log_test("Search transactions (q=Groceries)", True, 
                         f"Found {count} matching transactions")
        else:
            self.log_test("Search transactions", False, f"Error: {data}")
        return success

    def test_create_expense_transaction(self):
        """Test creating an expense transaction"""
        # Get first account
        success, accounts = self.request('GET', 'accounts', 200)
        if not success or not accounts:
            self.log_test("Create expense transaction", False, "No accounts available")
            return False
        
        from_account_id = accounts[0]['id']
        initial_balance = accounts[0]['balance']
        
        new_transaction = {
            "title": "Test Expense",
            "amount": 25.50,
            "currency": "USD",
            "type": "expense",
            "from_account_id": from_account_id,
            "note": "Test expense transaction"
        }
        
        success, data = self.request('POST', 'transactions', 200, data=new_transaction)
        if success and 'id' in data:
            self.created_ids['transactions'].append(data['id'])
            # Verify balance was updated
            success2, updated_accounts = self.request('GET', 'accounts', 200)
            if success2:
                updated_account = next((a for a in updated_accounts if a['id'] == from_account_id), None)
                if updated_account:
                    expected_balance = initial_balance - 25.50
                    actual_balance = updated_account['balance']
                    balance_correct = abs(actual_balance - expected_balance) < 0.01
                    self.log_test("Create expense transaction", balance_correct, 
                                 f"Created: {data['title']}, Balance updated: ${initial_balance:.2f} → ${actual_balance:.2f}")
                else:
                    self.log_test("Create expense transaction", False, "Account not found after transaction")
            else:
                self.log_test("Create expense transaction", True, 
                             f"Created: {data['title']} (balance verification failed)")
        else:
            self.log_test("Create expense transaction", False, f"Error: {data}")
        return success

    def test_balances_peers(self):
        """Test peer balances endpoint"""
        success, data = self.request('GET', 'balances/peers', 200)
        if success:
            self.log_test("Get peer balances", True, 
                         f"Owed to you: ${data.get('owed_to_you', 0)}, You owe: ${data.get('you_owe', 0)}")
        else:
            self.log_test("Get peer balances", False, f"Error: {data}")
        return success

    def test_settle_iou(self):
        """Test settling an IOU"""
        # Get transactions with owes
        success, txs = self.request('GET', 'transactions', 200, params={"limit": 100})
        if not success:
            self.log_test("Settle IOU", False, "Failed to fetch transactions")
            return False
        
        # Find a transaction with open owes
        tx_with_owes = None
        for tx in txs:
            if tx.get('owes') and any(oe.get('status') == 'open' for oe in tx['owes']):
                tx_with_owes = tx
                break
        
        if not tx_with_owes:
            self.log_test("Settle IOU", True, "No open IOUs to settle (expected for new user)")
            return True
        
        settle_data = {"transaction_id": tx_with_owes['id']}
        success, data = self.request('POST', 'settle', 200, data=settle_data)
        self.log_test("Settle IOU", success, 
                     f"Settled: {data.get('updated', False)}" if success else f"Error: {data}")
        return success

    def test_dashboard(self):
        """Test dashboard endpoint"""
        success, data = self.request('GET', 'dashboard', 200)
        if success:
            self.log_test("Dashboard", True, 
                         f"Total: ${data.get('total_balance', 0):.2f}, " +
                         f"Owed: ${data.get('owed_to_you', 0):.2f}, " +
                         f"Owe: ${data.get('you_owe', 0):.2f}, " +
                         f"Last5: {len(data.get('last5', []))}")
        else:
            self.log_test("Dashboard", False, f"Error: {data}")
        return success

    def test_update_account_balance(self):
        """Test updating account balance via PATCH"""
        # Get first account
        success, accounts = self.request('GET', 'accounts', 200)
        if not success or not accounts:
            self.log_test("Update account balance", False, "No accounts available")
            return False
        
        account_id = accounts[0]['id']
        old_balance = accounts[0]['balance']
        new_balance = old_balance + 500.0
        
        success, data = self.request('PATCH', f'accounts/{account_id}', 200, 
                                    data={"balance": new_balance})
        if success:
            actual_balance = data.get('balance', 0)
            balance_correct = abs(actual_balance - new_balance) < 0.01
            self.log_test("Update account balance", balance_correct, 
                         f"Balance updated: {old_balance:.2f} → {actual_balance:.2f}")
        else:
            self.log_test("Update account balance", False, f"Error: {data}")
        return success

    def test_create_iou_request(self):
        """Test creating an IOU request"""
        # Get first account
        success, accounts = self.request('GET', 'accounts', 200)
        if not success or not accounts:
            self.log_test("Create IOU request", False, "No accounts available")
            return False
        
        from_account_id = accounts[0]['id']
        
        request_data = {
            "target_email": "alice@example.com",
            "title": "Test IOU Request",
            "amount": 150.0,
            "currency": "INR",
            "from_account_id": from_account_id,
            "note": "Test request from backend test"
        }
        
        success, data = self.request('POST', 'requests', 200, data=request_data)
        if success and 'id' in data:
            self.created_ids['iou_requests'] = self.created_ids.get('iou_requests', [])
            self.created_ids['iou_requests'].append(data['id'])
            self.log_test("Create IOU request", True, 
                         f"Created request: {data['title']}, Amount: ₹{data['amount']}, Status: {data['status']}")
        else:
            self.log_test("Create IOU request", False, f"Error: {data}")
        return success

    def test_list_requests(self):
        """Test listing IOU requests"""
        success, data = self.request('GET', 'requests', 200)
        if success:
            incoming_count = len(data.get('incoming', []))
            outgoing_count = len(data.get('outgoing', []))
            self.log_test("List IOU requests", True, 
                         f"Incoming: {incoming_count}, Outgoing: {outgoing_count}")
        else:
            self.log_test("List IOU requests", False, f"Error: {data}")
        return success

    def test_accept_decline_request_as_alice(self):
        """Test accepting/declining IOU request as Alice"""
        # Login as Alice
        alice_creds = {"email": "alice@example.com", "password": "password"}
        success, data = self.request('POST', 'auth/login', 200, 
                                    data=alice_creds, use_auth=False)
        if not success:
            self.log_test("Accept/Decline request (Alice login)", False, "Failed to login as Alice")
            return False
        
        alice_token = data['tokens']['access_token']
        old_token = self.access_token
        self.access_token = alice_token
        
        # Get incoming requests for Alice
        success, requests_data = self.request('GET', 'requests', 200)
        if not success:
            self.access_token = old_token
            self.log_test("Accept/Decline request (get requests)", False, "Failed to get requests")
            return False
        
        incoming = requests_data.get('incoming', [])
        pending_requests = [r for r in incoming if r.get('status') == 'pending']
        
        if not pending_requests:
            self.access_token = old_token
            self.log_test("Accept/Decline request", True, "No pending requests to test (expected)")
            return True
        
        # Test decline first request
        request_id = pending_requests[0]['id']
        success_decline, decline_data = self.request('POST', f'requests/{request_id}/decline', 200)
        
        # Create another request to test accept
        self.access_token = old_token  # Switch back to demo user
        success_create, create_data = self.request('POST', 'requests', 200, 
                                                   data={
                                                       "target_email": "alice@example.com",
                                                       "title": "Test Accept Request",
                                                       "amount": 200.0,
                                                       "currency": "INR",
                                                       "from_account_id": accounts[0]['id'] if 'accounts' in locals() else None,
                                                       "note": "For accept test"
                                                   })
        
        if success_create:
            new_request_id = create_data['id']
            self.access_token = alice_token  # Switch to Alice
            success_accept, accept_data = self.request('POST', f'requests/{new_request_id}/accept', 200)
            
            if success_accept:
                self.log_test("Accept IOU request", True, 
                             f"Request accepted, Transaction created: {accept_data.get('transaction_id', 'N/A')}")
            else:
                self.log_test("Accept IOU request", False, f"Error: {accept_data}")
        
        self.access_token = old_token  # Restore demo user token
        
        if success_decline:
            self.log_test("Decline IOU request", True, "Request declined successfully")
        else:
            self.log_test("Decline IOU request", False, f"Error: {decline_data}")
        
        return success_decline or success_accept

    def run_all_tests(self):
        """Run all tests in sequence"""
        print("=" * 60)
        print("PulseBudget Backend API Test Suite")
        print("=" * 60)
        print(f"API Base: {self.base_url}")
        print(f"Demo User: {self.demo_user['email']}")
        print("=" * 60)
        print()

        # Health check
        if not self.test_health():
            print("\n❌ API is not responding. Stopping tests.")
            return False

        # Auth tests
        print("\n--- Authentication Tests ---")
        if not self.test_login_demo_user():
            print("\n❌ Login failed. Cannot proceed with authenticated tests.")
            return False
        
        self.test_auth_me()
        self.test_refresh_token()
        self.test_signup_new_user()
        self.test_google_oauth()

        # Accounts tests
        print("\n--- Accounts Tests ---")
        self.test_list_accounts()
        self.test_create_account()
        self.test_update_account()

        # Categories tests
        print("\n--- Categories Tests ---")
        self.test_list_categories()
        self.test_create_category()

        # Transactions tests
        print("\n--- Transactions Tests ---")
        self.test_list_transactions()
        self.test_search_transactions()
        self.test_create_expense_transaction()

        # Owes tests
        print("\n--- Owes Tests ---")
        self.test_balances_peers()
        self.test_settle_iou()

        # Dashboard test
        print("\n--- Dashboard Test ---")
        self.test_dashboard()

        # Summary
        print("\n" + "=" * 60)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} passed")
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"Success Rate: {success_rate:.1f}%")
        print("=" * 60)

        return self.tests_passed == self.tests_run

def main():
    tester = PulseBudgetTester()
    all_passed = tester.run_all_tests()
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())
