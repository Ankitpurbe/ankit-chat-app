#!/usr/bin/env python3
"""
Backend API Testing for Ankit Chat Bot
Tests all backend endpoints and integrations
"""

import requests
import json
import time
import sys
from datetime import datetime

# Backend URL from frontend/.env
BASE_URL = "https://ankit-chatbot.preview.emergentagent.com/api"

class BackendTester:
    def __init__(self):
        self.base_url = BASE_URL
        self.test_conversation_id = None
        self.test_results = []
        
    def log_test(self, test_name, success, message, details=None):
        """Log test results"""
        result = {
            "test": test_name,
            "success": success,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "details": details
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {message}")
        if details and not success:
            print(f"   Details: {details}")
    
    def test_api_health(self):
        """Test basic API health check"""
        try:
            response = requests.get(f"{self.base_url}/", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "Ankit Chat Bot API" in data["message"]:
                    self.log_test("API Health Check", True, "API is responding correctly")
                    return True
                else:
                    self.log_test("API Health Check", False, "Unexpected response format", data)
                    return False
            else:
                self.log_test("API Health Check", False, f"HTTP {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_test("API Health Check", False, f"Connection error: {str(e)}")
            return False
    
    def test_create_conversation(self):
        """Test creating a new conversation"""
        try:
            payload = {
                "title": "Test Conversation for Backend Testing",
                "persona_id": "default"
            }
            response = requests.post(f"{self.base_url}/conversations", 
                                   json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "id" in data and "title" in data:
                    self.test_conversation_id = data["id"]
                    self.log_test("Create Conversation", True, 
                                f"Created conversation with ID: {self.test_conversation_id}")
                    return True
                else:
                    self.log_test("Create Conversation", False, "Missing required fields", data)
                    return False
            else:
                self.log_test("Create Conversation", False, 
                            f"HTTP {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_test("Create Conversation", False, f"Error: {str(e)}")
            return False
    
    def test_get_conversations(self):
        """Test retrieving all conversations"""
        try:
            response = requests.get(f"{self.base_url}/conversations", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_test("Get Conversations", True, 
                                f"Retrieved {len(data)} conversations")
                    return True
                else:
                    self.log_test("Get Conversations", False, "Response is not a list", data)
                    return False
            else:
                self.log_test("Get Conversations", False, 
                            f"HTTP {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_test("Get Conversations", False, f"Error: {str(e)}")
            return False
    
    def test_send_chat_message(self):
        """Test sending a chat message and getting AI response"""
        if not self.test_conversation_id:
            self.log_test("Send Chat Message", False, "No test conversation available")
            return False
            
        try:
            payload = {
                "content": "Hello! Can you tell me about artificial intelligence in one sentence?",
                "conversation_id": self.test_conversation_id,
                "message_type": "text"
            }
            
            print("   Sending message to AI... (this may take 10-30 seconds)")
            response = requests.post(f"{self.base_url}/chat", 
                                   json=payload, timeout=60)
            
            if response.status_code == 200:
                data = response.json()
                if ("content" in data and "role" in data and 
                    data["role"] == "assistant" and len(data["content"]) > 10):
                    self.log_test("Send Chat Message", True, 
                                f"Received AI response: '{data['content'][:100]}...'")
                    return True
                else:
                    self.log_test("Send Chat Message", False, 
                                "Invalid AI response format", data)
                    return False
            else:
                self.log_test("Send Chat Message", False, 
                            f"HTTP {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_test("Send Chat Message", False, f"Error: {str(e)}")
            return False
    
    def test_get_messages(self):
        """Test retrieving messages from a conversation"""
        if not self.test_conversation_id:
            self.log_test("Get Messages", False, "No test conversation available")
            return False
            
        try:
            response = requests.get(f"{self.base_url}/conversations/{self.test_conversation_id}/messages", 
                                  timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) >= 2:  # Should have user + AI messages
                    user_msg = next((msg for msg in data if msg["role"] == "user"), None)
                    ai_msg = next((msg for msg in data if msg["role"] == "assistant"), None)
                    
                    if user_msg and ai_msg:
                        self.log_test("Get Messages", True, 
                                    f"Retrieved {len(data)} messages including user and AI responses")
                        return True
                    else:
                        self.log_test("Get Messages", False, 
                                    "Missing user or AI messages", data)
                        return False
                else:
                    self.log_test("Get Messages", False, 
                                f"Expected at least 2 messages, got {len(data) if isinstance(data, list) else 'non-list'}")
                    return False
            else:
                self.log_test("Get Messages", False, 
                            f"HTTP {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_test("Get Messages", False, f"Error: {str(e)}")
            return False
    
    def test_get_personas(self):
        """Test retrieving all personas"""
        try:
            response = requests.get(f"{self.base_url}/personas", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) >= 4:  # Should have 4 default personas
                    persona_ids = [p["id"] for p in data]
                    expected_personas = ["default", "creative", "technical", "educator"]
                    
                    if all(pid in persona_ids for pid in expected_personas):
                        self.log_test("Get Personas", True, 
                                    f"Retrieved {len(data)} personas including all defaults")
                        return True
                    else:
                        self.log_test("Get Personas", False, 
                                    f"Missing default personas. Found: {persona_ids}")
                        return False
                else:
                    self.log_test("Get Personas", False, 
                                f"Expected at least 4 personas, got {len(data) if isinstance(data, list) else 'non-list'}")
                    return False
            else:
                self.log_test("Get Personas", False, 
                            f"HTTP {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_test("Get Personas", False, f"Error: {str(e)}")
            return False
    
    def test_update_conversation_persona(self):
        """Test updating conversation persona"""
        if not self.test_conversation_id:
            self.log_test("Update Conversation Persona", False, "No test conversation available")
            return False
            
        try:
            # Update to creative persona
            response = requests.put(f"{self.base_url}/conversations/{self.test_conversation_id}/persona?persona_id=creative", 
                                  timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    self.log_test("Update Conversation Persona", True, 
                                "Successfully updated conversation persona to creative")
                    return True
                else:
                    self.log_test("Update Conversation Persona", False, 
                                "Success flag not returned", data)
                    return False
            else:
                self.log_test("Update Conversation Persona", False, 
                            f"HTTP {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_test("Update Conversation Persona", False, f"Error: {str(e)}")
            return False
    
    def test_image_generation(self):
        """Test DALL-E image generation"""
        if not self.test_conversation_id:
            self.log_test("Image Generation", False, "No test conversation available")
            return False
            
        try:
            payload = {
                "prompt": "A simple cartoon robot waving hello",
                "conversation_id": self.test_conversation_id
            }
            
            print("   Generating image with DALL-E... (this may take 30-60 seconds)")
            response = requests.post(f"{self.base_url}/generate-image", 
                                   json=payload, timeout=120)
            
            if response.status_code == 200:
                data = response.json()
                if ("image_data" in data and data["image_data"] and 
                    "message_type" in data and data["message_type"] == "image"):
                    # Verify it's valid base64
                    try:
                        import base64
                        base64.b64decode(data["image_data"])
                        self.log_test("Image Generation", True, 
                                    "Successfully generated image with DALL-E")
                        return True
                    except:
                        self.log_test("Image Generation", False, 
                                    "Invalid base64 image data")
                        return False
                else:
                    self.log_test("Image Generation", False, 
                                "Missing image_data or incorrect message_type", data)
                    return False
            else:
                self.log_test("Image Generation", False, 
                            f"HTTP {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_test("Image Generation", False, f"Error: {str(e)}")
            return False
    
    def test_delete_conversation(self):
        """Test deleting a conversation"""
        if not self.test_conversation_id:
            self.log_test("Delete Conversation", False, "No test conversation available")
            return False
            
        try:
            response = requests.delete(f"{self.base_url}/conversations/{self.test_conversation_id}", 
                                     timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    self.log_test("Delete Conversation", True, 
                                "Successfully deleted test conversation")
                    return True
                else:
                    self.log_test("Delete Conversation", False, 
                                "Success flag not returned", data)
                    return False
            else:
                self.log_test("Delete Conversation", False, 
                            f"HTTP {response.status_code}", response.text)
                return False
        except Exception as e:
            self.log_test("Delete Conversation", False, f"Error: {str(e)}")
            return False
    
    def run_all_tests(self):
        """Run all backend tests in sequence"""
        print(f"🚀 Starting Ankit Chat Bot Backend Tests")
        print(f"📡 Testing API at: {self.base_url}")
        print("=" * 60)
        
        # Test sequence based on dependencies
        tests = [
            self.test_api_health,
            self.test_get_personas,
            self.test_create_conversation,
            self.test_get_conversations,
            self.test_send_chat_message,
            self.test_get_messages,
            self.test_update_conversation_persona,
            self.test_image_generation,
            self.test_delete_conversation
        ]
        
        passed = 0
        total = len(tests)
        
        for test in tests:
            try:
                if test():
                    passed += 1
                time.sleep(1)  # Brief pause between tests
            except Exception as e:
                print(f"❌ FAIL {test.__name__}: Unexpected error: {str(e)}")
        
        print("=" * 60)
        print(f"📊 Test Results: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All backend tests PASSED! The Ankit Chat Bot API is working correctly.")
        else:
            print(f"⚠️  {total - passed} tests FAILED. See details above.")
        
        return passed == total

def main():
    tester = BackendTester()
    success = tester.run_all_tests()
    
    # Save detailed results
    with open('/app/backend_test_results.json', 'w') as f:
        json.dump(tester.test_results, f, indent=2)
    
    print(f"\n📄 Detailed results saved to: /app/backend_test_results.json")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())