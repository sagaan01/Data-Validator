#!/usr/bin/env python3
"""
Integration Testing Framework for ETL Systems
Handles the fifth most common ETL testing pain point: Integration Testing
"""

import json
import time
import asyncio
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Union
import logging
import requests
import pytest
from unittest.mock import Mock, patch, MagicMock
import sqlite3
import tempfile
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MockService:
    """Mock service for testing integrations"""
    
    def __init__(self, name: str, port: int = 8000):
        self.name = name
        self.port = port
        self.endpoints = {}
        self.request_history = []
        self.response_data = {}
        self.error_scenarios = {}
        
    def add_endpoint(self, path: str, method: str = "GET", response: Any = None, status_code: int = 200):
        """Add a mock endpoint"""
        key = f"{method}:{path}"
        self.endpoints[key] = {
            "response": response or {"status": "success", "message": f"Mock response from {self.name}"},
            "status_code": status_code
        }
        logger.info(f"Added mock endpoint: {method} {path}")
    
    def add_error_scenario(self, path: str, method: str = "GET", error_type: str = "timeout", delay: float = 0):
        """Add error scenarios for testing"""
        key = f"{method}:{path}"
        self.error_scenarios[key] = {
            "error_type": error_type,
            "delay": delay
        }
        logger.info(f"Added error scenario: {error_type} for {method} {path}")
    
    def get_response(self, path: str, method: str = "GET", **kwargs) -> Dict[str, Any]:
        """Get mock response for an endpoint"""
        key = f"{method}:{path}"
        
        # Record request
        self.request_history.append({
            "timestamp": datetime.now().isoformat(),
            "method": method,
            "path": path,
            "params": kwargs
        })
        
        # Check for error scenarios
        if key in self.error_scenarios:
            scenario = self.error_scenarios[key]
            
            if scenario["delay"] > 0:
                time.sleep(scenario["delay"])
            
            if scenario["error_type"] == "timeout":
                raise requests.exceptions.Timeout("Mock timeout")
            elif scenario["error_type"] == "connection_error":
                raise requests.exceptions.ConnectionError("Mock connection error")
            elif scenario["error_type"] == "server_error":
                return {"error": "Internal Server Error"}, 500
        
        # Return normal response
        if key in self.endpoints:
            return self.endpoints[key]["response"], self.endpoints[key]["status_code"]
        else:
            return {"error": "Endpoint not found"}, 404

class ContractValidator:
    """Contract validation for API testing"""
    
    def __init__(self):
        self.contracts = {}
        
    def define_contract(self, service_name: str, endpoint: str, contract: Dict[str, Any]):
        """Define a contract for an API endpoint"""
        if service_name not in self.contracts:
            self.contracts[service_name] = {}
        
        self.contracts[service_name][endpoint] = contract
        logger.info(f"Defined contract for {service_name}:{endpoint}")
    
    def validate_response(self, service_name: str, endpoint: str, response: Dict[str, Any]) -> Dict[str, Any]:
        """Validate a response against a defined contract"""
        if service_name not in self.contracts or endpoint not in self.contracts[service_name]:
            return {"valid": False, "error": "No contract defined"}
        
        contract = self.contracts[service_name][endpoint]
        validation_result = {"valid": True, "errors": []}
        
        # Validate required fields
        required_fields = contract.get("required_fields", [])
        for field in required_fields:
            if field not in response:
                validation_result["valid"] = False
                validation_result["errors"].append(f"Missing required field: {field}")
        
        # Validate field types
        field_types = contract.get("field_types", {})
        for field, expected_type in field_types.items():
            if field in response:
                actual_type = type(response[field]).__name__
                if actual_type != expected_type:
                    validation_result["valid"] = False
                    validation_result["errors"].append(f"Field {field} has wrong type: expected {expected_type}, got {actual_type}")
        
        # Validate field constraints
        field_constraints = contract.get("field_constraints", {})
        for field, constraints in field_constraints.items():
            if field in response:
                value = response[field]
                
                if "min_length" in constraints and len(str(value)) < constraints["min_length"]:
                    validation_result["valid"] = False
                    validation_result["errors"].append(f"Field {field} too short: {len(str(value))} < {constraints['min_length']}")
                
                if "max_length" in constraints and len(str(value)) > constraints["max_length"]:
                    validation_result["valid"] = False
                    validation_result["errors"].append(f"Field {field} too long: {len(str(value))} > {constraints['max_length']}")
                
                if "min_value" in constraints and value < constraints["min_value"]:
                    validation_result["valid"] = False
                    validation_result["errors"].append(f"Field {field} too small: {value} < {constraints['min_value']}")
                
                if "max_value" in constraints and value > constraints["max_value"]:
                    validation_result["valid"] = False
                    validation_result["errors"].append(f"Field {field} too large: {value} > {constraints['max_value']}")
        
        return validation_result

class ETLIntegrationTester:
    """Main ETL Integration Testing Framework"""
    
    def __init__(self):
        self.mock_services = {}
        self.contract_validator = ContractValidator()
        self.test_results = []
        self.test_scenarios = []
        
    def create_mock_services(self):
        """Create mock services for testing"""
        # Mock Customer Service
        customer_service = MockService("customer-service", 8001)
        customer_service.add_endpoint("/customers", "GET", {
            "customers": [
                {"id": 1, "name": "John Doe", "email": "john@example.com"},
                {"id": 2, "name": "Jane Smith", "email": "jane@example.com"}
            ]
        })
        customer_service.add_endpoint("/customers/1", "GET", {
            "id": 1, "name": "John Doe", "email": "john@example.com", "status": "active"
        })
        customer_service.add_endpoint("/customers", "POST", {"id": 3, "status": "created"}, 201)
        
        # Add error scenarios
        customer_service.add_error_scenario("/customers", "GET", "timeout", 2.0)
        customer_service.add_error_scenario("/customers/999", "GET", "server_error")
        
        self.mock_services["customer-service"] = customer_service
        
        # Mock Order Service
        order_service = MockService("order-service", 8002)
        order_service.add_endpoint("/orders", "GET", {
            "orders": [
                {"id": 1, "customer_id": 1, "total": 99.99, "status": "completed"},
                {"id": 2, "customer_id": 2, "total": 149.99, "status": "pending"}
            ]
        })
        order_service.add_endpoint("/orders/1", "GET", {
            "id": 1, "customer_id": 1, "total": 99.99, "status": "completed", "items": 3
        })
        
        self.mock_services["order-service"] = order_service
        
        # Mock Database Service
        db_service = MockService("database-service", 8003)
        db_service.add_endpoint("/query", "POST", {
            "results": [{"count": 150, "avg_total": 125.50}],
            "execution_time": 0.045
        })
        db_service.add_endpoint("/health", "GET", {"status": "healthy", "connections": 5})
        
        self.mock_services["database-service"] = db_service
        
        logger.info(f"Created {len(self.mock_services)} mock services")
    
    def define_api_contracts(self):
        """Define API contracts for validation"""
        # Customer Service Contracts
        self.contract_validator.define_contract("customer-service", "/customers", {
            "required_fields": ["customers"],
            "field_types": {"customers": "list"},
            "field_constraints": {}
        })
        
        self.contract_validator.define_contract("customer-service", "/customers/1", {
            "required_fields": ["id", "name", "email"],
            "field_types": {"id": "int", "name": "str", "email": "str"},
            "field_constraints": {
                "name": {"min_length": 1, "max_length": 100},
                "email": {"min_length": 5, "max_length": 100}
            }
        })
        
        # Order Service Contracts
        self.contract_validator.define_contract("order-service", "/orders", {
            "required_fields": ["orders"],
            "field_types": {"orders": "list"},
            "field_constraints": {}
        })
        
        self.contract_validator.define_contract("order-service", "/orders/1", {
            "required_fields": ["id", "customer_id", "total", "status"],
            "field_types": {"id": "int", "customer_id": "int", "total": "float", "status": "str"},
            "field_constraints": {
                "total": {"min_value": 0.0, "max_value": 10000.0}
            }
        })
        
        logger.info("Defined API contracts for validation")
    
    def test_service_integration(self, service_name: str, endpoint: str, method: str = "GET", **kwargs) -> Dict[str, Any]:
        """Test integration with a specific service endpoint"""
        if service_name not in self.mock_services:
            return {"success": False, "error": f"Service {service_name} not found"}
        
        service = self.mock_services[service_name]
        start_time = time.time()
        
        try:
            # Make request to mock service
            response, status_code = service.get_response(endpoint, method, **kwargs)
            response_time = time.time() - start_time
            
            # Validate response against contract
            validation_result = self.contract_validator.validate_response(service_name, endpoint, response)
            
            test_result = {
                "service": service_name,
                "endpoint": endpoint,
                "method": method,
                "status_code": status_code,
                "response_time": round(response_time, 4),
                "response": response,
                "contract_valid": validation_result["valid"],
                "validation_errors": validation_result.get("errors", []),
                "success": status_code < 400 and validation_result["valid"],
                "timestamp": datetime.now().isoformat()
            }
            
            self.test_results.append(test_result)
            return test_result
            
        except Exception as e:
            response_time = time.time() - start_time
            test_result = {
                "service": service_name,
                "endpoint": endpoint,
                "method": method,
                "error": str(e),
                "response_time": round(response_time, 4),
                "success": False,
                "timestamp": datetime.now().isoformat()
            }
            
            self.test_results.append(test_result)
            return test_result
    
    def test_end_to_end_workflow(self, workflow_name: str, steps: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Test end-to-end workflow across multiple services"""
        logger.info(f"Testing end-to-end workflow: {workflow_name}")
        
        workflow_result = {
            "workflow_name": workflow_name,
            "start_time": datetime.now().isoformat(),
            "steps": [],
            "overall_success": True,
            "total_duration": 0
        }
        
        start_time = time.time()
        
        for i, step in enumerate(steps):
            step_result = self.test_service_integration(
                step["service"],
                step["endpoint"],
                step.get("method", "GET"),
                **step.get("params", {})
            )
            
            step_result["step_number"] = i + 1
            step_result["step_name"] = step.get("name", f"Step {i + 1}")
            
            workflow_result["steps"].append(step_result)
            
            if not step_result["success"]:
                workflow_result["overall_success"] = False
                logger.warning(f"Step {i + 1} failed: {step_result.get('error', 'Unknown error')}")
        
        workflow_result["total_duration"] = round(time.time() - start_time, 4)
        workflow_result["end_time"] = datetime.now().isoformat()
        
        self.test_scenarios.append(workflow_result)
        return workflow_result
    
    def test_data_flow_integration(self) -> Dict[str, Any]:
        """Test data flow integration between services"""
        logger.info("Testing data flow integration")
        
        # Test customer data retrieval
        customer_result = self.test_service_integration("customer-service", "/customers", "GET")
        
        if not customer_result["success"]:
            return {"success": False, "error": "Customer service failed"}
        
        customers = customer_result["response"]["customers"]
        customer_ids = [c["id"] for c in customers]
        
        # Test order data retrieval for each customer
        order_results = []
        for customer_id in customer_ids:
            order_result = self.test_service_integration(
                "order-service", 
                "/orders", 
                "GET", 
                customer_id=customer_id
            )
            order_results.append(order_result)
        
        # Test database query with aggregated data
        db_result = self.test_service_integration(
            "database-service",
            "/query",
            "POST",
            query="SELECT COUNT(*) as count, AVG(total) as avg_total FROM orders"
        )
        
        # Validate data consistency
        data_consistency = {
            "customer_count": len(customers),
            "order_results_count": len(order_results),
            "database_available": db_result["success"],
            "overall_consistency": len(customers) > 0 and len(order_results) > 0 and db_result["success"]
        }
        
        return {
            "success": data_consistency["overall_consistency"],
            "data_consistency": data_consistency,
            "customer_result": customer_result,
            "order_results": order_results,
            "database_result": db_result
        }
    
    def test_error_scenarios(self) -> List[Dict[str, Any]]:
        """Test various error scenarios"""
        logger.info("Testing error scenarios")
        
        error_tests = [
            {
                "name": "Service Timeout",
                "service": "customer-service",
                "endpoint": "/customers",
                "method": "GET",
                "expected_error": "timeout"
            },
            {
                "name": "Invalid Endpoint",
                "service": "customer-service",
                "endpoint": "/customers/999",
                "method": "GET",
                "expected_error": "server_error"
            },
            {
                "name": "Missing Service",
                "service": "non-existent-service",
                "endpoint": "/test",
                "method": "GET",
                "expected_error": "service_not_found"
            }
        ]
        
        error_results = []
        for test in error_tests:
            result = self.test_service_integration(
                test["service"],
                test["endpoint"],
                test["method"]
            )
            
            result["test_name"] = test["name"]
            result["expected_error"] = test["expected_error"]
            result["error_handled_correctly"] = not result["success"]
            
            error_results.append(result)
        
        return error_results
    
    def run_performance_tests(self, iterations: int = 10) -> Dict[str, Any]:
        """Run performance tests on integrations"""
        logger.info(f"Running performance tests with {iterations} iterations")
        
        performance_results = {
            "endpoint": "/customers",
            "service": "customer-service",
            "iterations": iterations,
            "response_times": [],
            "success_count": 0,
            "error_count": 0
        }
        
        for i in range(iterations):
            result = self.test_service_integration("customer-service", "/customers", "GET")
            
            if result["success"]:
                performance_results["success_count"] += 1
                performance_results["response_times"].append(result["response_time"])
            else:
                performance_results["error_count"] += 1
        
        # Calculate performance metrics
        if performance_results["response_times"]:
            performance_results["avg_response_time"] = round(
                sum(performance_results["response_times"]) / len(performance_results["response_times"]), 4
            )
            performance_results["min_response_time"] = min(performance_results["response_times"])
            performance_results["max_response_time"] = max(performance_results["response_times"])
            performance_results["success_rate"] = round(
                (performance_results["success_count"] / iterations) * 100, 2
            )
        
        return performance_results
    
    def generate_integration_report(self) -> str:
        """Generate comprehensive integration testing report"""
        total_tests = len(self.test_results)
        successful_tests = sum(1 for r in self.test_results if r["success"])
        failed_tests = total_tests - successful_tests
        
        # Calculate average response time
        response_times = [r["response_time"] for r in self.test_results if "response_time" in r]
        avg_response_time = round(sum(response_times) / len(response_times), 4) if response_times else 0
        
        # Service breakdown
        service_results = {}
        for result in self.test_results:
            service = result["service"]
            if service not in service_results:
                service_results[service] = {"total": 0, "success": 0, "failed": 0}
            
            service_results[service]["total"] += 1
            if result["success"]:
                service_results[service]["success"] += 1
            else:
                service_results[service]["failed"] += 1
        
        report = f"""
=== ETL INTEGRATION TESTING REPORT ===
Generated: {datetime.now().isoformat()}

OVERALL RESULTS:
- Total Tests: {total_tests}
- Successful: {successful_tests}
- Failed: {failed_tests}
- Success Rate: {round((successful_tests / total_tests) * 100, 2) if total_tests > 0 else 0}%
- Average Response Time: {avg_response_time}s

SERVICE BREAKDOWN:
"""
        
        for service, stats in service_results.items():
            success_rate = round((stats["success"] / stats["total"]) * 100, 2)
            report += f"- {service}: {stats['success']}/{stats['total']} ({success_rate}%)\n"
        
        # Workflow results
        if self.test_scenarios:
            report += f"\nWORKFLOW TESTING:\n"
            for scenario in self.test_scenarios:
                status = "✅ PASS" if scenario["overall_success"] else "❌ FAIL"
                report += f"- {scenario['workflow_name']}: {status} ({scenario['total_duration']}s)\n"
        
        # Recent test results
        report += f"\nRECENT TEST RESULTS:\n"
        for result in self.test_results[-5:]:  # Show last 5 results
            status = "✅ PASS" if result["success"] else "❌ FAIL"
            report += f"- {result['service']}{result['endpoint']}: {status} ({result.get('response_time', 'N/A')}s)\n"
        
        return report
    
    def save_results(self, filename: str = "integration_test_results.json"):
        """Save test results to JSON file"""
        results = {
            "test_results": self.test_results,
            "test_scenarios": self.test_scenarios,
            "mock_services": {name: {
                "endpoints": len(service.endpoints),
                "request_history_count": len(service.request_history)
            } for name, service in self.mock_services.items()},
            "summary": {
                "total_tests": len(self.test_results),
                "successful_tests": sum(1 for r in self.test_results if r["success"]),
                "failed_tests": sum(1 for r in self.test_results if not r["success"])
            }
        }
        
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        logger.info(f"Results saved to {filename}")

def main():
    """Main execution function demonstrating integration testing capabilities"""
    print("🚀 Starting ETL Integration Testing Demo")
    print("=" * 50)
    
    # Initialize tester
    tester = ETLIntegrationTester()
    
    # Create mock services
    print("🔧 Creating mock services...")
    tester.create_mock_services()
    
    # Define API contracts
    print("\n📋 Defining API contracts...")
    tester.define_api_contracts()
    
    # Test individual service integrations
    print("\n🔍 Testing individual service integrations...")
    services_to_test = [
        ("customer-service", "/customers", "GET"),
        ("customer-service", "/customers/1", "GET"),
        ("order-service", "/orders", "GET"),
        ("order-service", "/orders/1", "GET"),
        ("database-service", "/health", "GET")
    ]
    
    for service, endpoint, method in services_to_test:
        result = tester.test_service_integration(service, endpoint, method)
        status = "✅ PASS" if result["success"] else "❌ FAIL"
        print(f"{status} {service}{endpoint} ({method})")
    
    # Test end-to-end workflow
    print("\n🔄 Testing end-to-end workflow...")
    workflow_steps = [
        {"name": "Get Customers", "service": "customer-service", "endpoint": "/customers", "method": "GET"},
        {"name": "Get Orders", "service": "order-service", "endpoint": "/orders", "method": "GET"},
        {"name": "Query Database", "service": "database-service", "endpoint": "/query", "method": "POST"}
    ]
    
    workflow_result = tester.test_end_to_end_workflow("Customer Order Analysis", workflow_steps)
    print(f"Workflow Result: {'✅ PASS' if workflow_result['overall_success'] else '❌ FAIL'}")
    
    # Test data flow integration
    print("\n📊 Testing data flow integration...")
    data_flow_result = tester.test_data_flow_integration()
    print(f"Data Flow Result: {'✅ PASS' if data_flow_result['success'] else '❌ FAIL'}")
    
    # Test error scenarios
    print("\n⚠️  Testing error scenarios...")
    error_results = tester.test_error_scenarios()
    for result in error_results:
        status = "✅ HANDLED" if result["error_handled_correctly"] else "❌ NOT HANDLED"
        print(f"{status} {result['test_name']}")
    
    # Run performance tests
    print("\n⚡ Running performance tests...")
    performance_result = tester.run_performance_tests(iterations=5)
    print(f"Performance Test: Avg Response Time: {performance_result.get('avg_response_time', 'N/A')}s")
    
    # Generate and display report
    print("\n📋 Integration Testing Report:")
    report = tester.generate_integration_report()
    print(report)
    
    # Save results
    tester.save_results()
    
    print("\n✅ ETL Integration Testing Demo Completed!")
    print("Results saved to integration_test_results.json")

if __name__ == "__main__":
    main()
