#!/usr/bin/env python3
"""
Schema Evolution Testing Framework
Handles the fourth most common ETL testing pain point: Schema Evolution Testing
"""

import json
import yaml
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union, Tuple
import pandas as pd
import numpy as np
import logging
from jsonschema import validate, ValidationError
from cerberus import Validator
from marshmallow import Schema, fields, ValidationError as MarshmallowValidationError
from pydantic import BaseModel, ValidationError as PydanticValidationError
from deepdiff import DeepDiff
import jsondiff

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SchemaVersion:
    def __init__(self, version: str, schema: Dict[str, Any], metadata: Optional[Dict[str, Any]] = None):
        self.version = version
        self.schema = schema
        self.metadata = metadata or {}
        self.created_at = datetime.now()
    
    def __repr__(self):
        return f"SchemaVersion(version='{self.version}', fields={len(self.schema)})"

class SchemaEvolutionTester:
    def __init__(self):
        """Initialize the Schema Evolution Tester"""
        self.schema_versions = {}
        self.migration_tests = []
        self.compatibility_results = {}
        self.test_data = {}
        
    def add_schema_version(self, version: str, schema: Dict[str, Any], metadata: Optional[Dict[str, Any]] = None):
        """Add a new schema version"""
        schema_version = SchemaVersion(version, schema, metadata)
        self.schema_versions[version] = schema_version
        logger.info(f"Added schema version {version} with {len(schema)} fields")
    
    def create_sample_schemas(self):
        """Create sample schemas for demonstration"""
        # Version 1.0 - Basic customer schema
        schema_v1 = {
            "customer_id": {"type": "integer", "required": True},
            "name": {"type": "string", "required": True, "max_length": 100},
            "email": {"type": "string", "required": True, "format": "email"},
            "age": {"type": "integer", "required": False, "min": 0, "max": 120},
            "created_date": {"type": "string", "required": True, "format": "date"}
        }
        
        # Version 1.1 - Added phone and address
        schema_v1_1 = {
            "customer_id": {"type": "integer", "required": True},
            "name": {"type": "string", "required": True, "max_length": 100},
            "email": {"type": "string", "required": True, "format": "email"},
            "age": {"type": "integer", "required": False, "min": 0, "max": 120},
            "created_date": {"type": "string", "required": True, "format": "date"},
            "phone": {"type": "string", "required": False, "pattern": r"^\+?[\d\s\-\(\)]+$"},
            "address": {"type": "string", "required": False, "max_length": 200}
        }
        
        # Version 2.0 - Major changes: split name, added preferences
        schema_v2 = {
            "customer_id": {"type": "integer", "required": True},
            "first_name": {"type": "string", "required": True, "max_length": 50},
            "last_name": {"type": "string", "required": True, "max_length": 50},
            "email": {"type": "string", "required": True, "format": "email"},
            "age": {"type": "integer", "required": False, "min": 0, "max": 120},
            "created_date": {"type": "string", "required": True, "format": "date"},
            "phone": {"type": "string", "required": False, "pattern": r"^\+?[\d\s\-\(\)]+$"},
            "address": {"type": "string", "required": False, "max_length": 200},
            "preferences": {"type": "object", "required": False, "properties": {
                "newsletter": {"type": "boolean"},
                "marketing": {"type": "boolean"},
                "language": {"type": "string", "enum": ["en", "es", "fr"]}
            }}
        }
        
        # Version 2.1 - Added validation rules and removed deprecated fields
        schema_v2_1 = {
            "customer_id": {"type": "integer", "required": True, "minimum": 1},
            "first_name": {"type": "string", "required": True, "max_length": 50, "min_length": 1},
            "last_name": {"type": "string", "required": True, "max_length": 50, "min_length": 1},
            "email": {"type": "string", "required": True, "format": "email"},
            "age": {"type": "integer", "required": False, "minimum": 0, "maximum": 120},
            "created_date": {"type": "string", "required": True, "format": "date"},
            "phone": {"type": "string", "required": False, "pattern": r"^\+?[\d\s\-\(\)]+$"},
            "address": {"type": "string", "required": False, "max_length": 200},
            "preferences": {"type": "object", "required": False, "properties": {
                "newsletter": {"type": "boolean"},
                "marketing": {"type": "boolean"},
                "language": {"type": "string", "enum": ["en", "es", "fr"]}
            }},
            "status": {"type": "string", "required": False, "enum": ["active", "inactive", "suspended"]}
        }
        
        # Add schemas
        self.add_schema_version("1.0", schema_v1, {"description": "Initial customer schema"})
        self.add_schema_version("1.1", schema_v1_1, {"description": "Added phone and address fields"})
        self.add_schema_version("2.0", schema_v2, {"description": "Major refactor: split name, added preferences"})
        self.add_schema_version("2.1", schema_v2_1, {"description": "Enhanced validation and added status"})
    
    def generate_test_data(self, schema_version: str, num_records: int = 100) -> List[Dict[str, Any]]:
        """Generate test data for a specific schema version"""
        if schema_version not in self.schema_versions:
            raise ValueError(f"Schema version {schema_version} not found")
        
        schema = self.schema_versions[schema_version].schema
        test_data = []
        
        for i in range(num_records):
            record = {}
            
            for field_name, field_config in schema.items():
                field_type = field_config.get("type")
                required = field_config.get("required", False)
                
                if field_type == "integer":
                    if field_name == "customer_id":
                        record[field_name] = i + 1
                    elif field_name == "age":
                        record[field_name] = np.random.randint(18, 80)
                    else:
                        min_val = field_config.get("minimum", 0)
                        max_val = field_config.get("maximum", 1000)
                        record[field_name] = np.random.randint(min_val, max_val)
                
                elif field_type == "string":
                    if field_name == "name":
                        record[field_name] = f"Customer_{i+1}"
                    elif field_name == "first_name":
                        record[field_name] = f"First_{i+1}"
                    elif field_name == "last_name":
                        record[field_name] = f"Last_{i+1}"
                    elif field_name == "email":
                        record[field_name] = f"customer_{i+1}@example.com"
                    elif field_name == "phone":
                        record[field_name] = f"+1-555-{str(i+1).zfill(3)}-{str(i+1).zfill(4)}"
                    elif field_name == "address":
                        record[field_name] = f"Address {i+1}, City, State"
                    elif field_name == "language":
                        record[field_name] = np.random.choice(["en", "es", "fr"])
                    elif field_name == "status":
                        record[field_name] = np.random.choice(["active", "inactive", "suspended"])
                    else:
                        record[field_name] = f"Value_{i+1}"
                
                elif field_type == "boolean":
                    record[field_name] = np.random.choice([True, False])
                
                elif field_type == "object":
                    if field_name == "preferences":
                        record[field_name] = {
                            "newsletter": np.random.choice([True, False]),
                            "marketing": np.random.choice([True, False]),
                            "language": np.random.choice(["en", "es", "fr"])
                        }
                
                elif field_type == "string" and "format" in field_config:
                    if field_config["format"] == "date":
                        record[field_name] = (datetime.now() - timedelta(days=np.random.randint(0, 365))).strftime("%Y-%m-%d")
                    elif field_config["format"] == "email":
                        record[field_name] = f"customer_{i+1}@example.com"
            
            test_data.append(record)
        
        self.test_data[schema_version] = test_data
        logger.info(f"Generated {num_records} test records for schema version {schema_version}")
        return test_data
    
    def test_schema_compatibility(self, from_version: str, to_version: str) -> Dict[str, Any]:
        """Test compatibility between two schema versions"""
        if from_version not in self.schema_versions or to_version not in self.schema_versions:
            raise ValueError("One or both schema versions not found")
        
        from_schema = self.schema_versions[from_version].schema
        to_schema = self.schema_versions[to_version].schema
        
        # Analyze schema changes
        compatibility_analysis = {
            "from_version": from_version,
            "to_version": to_version,
            "timestamp": datetime.now().isoformat(),
            "changes": {},
            "compatibility_score": 0,
            "breaking_changes": [],
            "safe_changes": [],
            "recommendations": []
        }
        
        # Find added fields
        added_fields = set(to_schema.keys()) - set(from_schema.keys())
        compatibility_analysis["changes"]["added_fields"] = list(added_fields)
        
        # Find removed fields
        removed_fields = set(from_schema.keys()) - set(to_schema.keys())
        compatibility_analysis["changes"]["removed_fields"] = list(removed_fields)
        
        # Find modified fields
        modified_fields = {}
        for field in set(from_schema.keys()) & set(to_schema.keys()):
            if from_schema[field] != to_schema[field]:
                modified_fields[field] = {
                    "from": from_schema[field],
                    "to": to_schema[field]
                }
        compatibility_analysis["changes"]["modified_fields"] = modified_fields
        
        # Analyze breaking changes
        breaking_changes = []
        safe_changes = []
        
        # Removed required fields are breaking
        for field in removed_fields:
            if from_schema[field].get("required", False):
                breaking_changes.append(f"Removed required field: {field}")
            else:
                safe_changes.append(f"Removed optional field: {field}")
        
        # Type changes are breaking
        for field, changes in modified_fields.items():
            from_type = changes["from"].get("type")
            to_type = changes["to"].get("type")
            
            if from_type != to_type:
                breaking_changes.append(f"Type change for {field}: {from_type} -> {to_type}")
            
            # Constraint changes
            if "minimum" in changes["from"] and "minimum" in changes["to"]:
                if changes["to"]["minimum"] > changes["from"]["minimum"]:
                    breaking_changes.append(f"Minimum value increased for {field}")
            
            if "maximum" in changes["from"] and "maximum" in changes["to"]:
                if changes["to"]["maximum"] < changes["from"]["maximum"]:
                    breaking_changes.append(f"Maximum value decreased for {field}")
            
            if "max_length" in changes["from"] and "max_length" in changes["to"]:
                if changes["to"]["max_length"] < changes["from"]["max_length"]:
                    breaking_changes.append(f"Max length decreased for {field}")
        
        # Added fields are generally safe
        for field in added_fields:
            if to_schema[field].get("required", False):
                breaking_changes.append(f"Added required field: {field}")
            else:
                safe_changes.append(f"Added optional field: {field}")
        
        compatibility_analysis["breaking_changes"] = breaking_changes
        compatibility_analysis["safe_changes"] = safe_changes
        
        # Calculate compatibility score
        total_changes = len(added_fields) + len(removed_fields) + len(modified_fields)
        if total_changes == 0:
            compatibility_score = 100
        else:
            breaking_ratio = len(breaking_changes) / total_changes
            compatibility_score = max(0, 100 - (breaking_ratio * 100))
        
        compatibility_analysis["compatibility_score"] = round(compatibility_score, 2)
        
        # Generate recommendations
        if breaking_changes:
            compatibility_analysis["recommendations"].append("Schema migration required - breaking changes detected")
            compatibility_analysis["recommendations"].append("Consider using data transformation layer")
        else:
            compatibility_analysis["recommendations"].append("Schema is backward compatible")
        
        if added_fields:
            compatibility_analysis["recommendations"].append("New fields available for enhanced functionality")
        
        self.compatibility_results[f"{from_version}_to_{to_version}"] = compatibility_analysis
        return compatibility_analysis
    
    def test_data_migration(self, from_version: str, to_version: str) -> Dict[str, Any]:
        """Test data migration between schema versions"""
        if from_version not in self.test_data or to_version not in self.schema_versions:
            raise ValueError("Test data or target schema not available")
        
        source_data = self.test_data[from_version]
        target_schema = self.schema_versions[to_version].schema
        
        migration_results = {
            "from_version": from_version,
            "to_version": to_version,
            "timestamp": datetime.now().isoformat(),
            "total_records": len(source_data),
            "successful_migrations": 0,
            "failed_migrations": 0,
            "migration_errors": [],
            "data_loss": [],
            "transformed_data": []
        }
        
        for i, record in enumerate(source_data):
            try:
                # Transform record to new schema
                transformed_record = self._transform_record(record, from_version, to_version)
                
                # Validate against new schema
                validation_result = self._validate_record(transformed_record, target_schema)
                
                if validation_result["valid"]:
                    migration_results["successful_migrations"] += 1
                    migration_results["transformed_data"].append(transformed_record)
                else:
                    migration_results["failed_migrations"] += 1
                    migration_results["migration_errors"].append({
                        "record_index": i,
                        "errors": validation_result["errors"]
                    })
                
            except Exception as e:
                migration_results["failed_migrations"] += 1
                migration_results["migration_errors"].append({
                    "record_index": i,
                    "error": str(e)
                })
        
        # Calculate success rate
        success_rate = (migration_results["successful_migrations"] / migration_results["total_records"]) * 100
        migration_results["success_rate"] = round(success_rate, 2)
        
        return migration_results
    
    def _transform_record(self, record: Dict[str, Any], from_version: str, to_version: str) -> Dict[str, Any]:
        """Transform a record from one schema version to another"""
        transformed = record.copy()
        
        # Handle specific version transformations
        if from_version == "1.0" and to_version == "2.0":
            # Split name into first_name and last_name
            if "name" in transformed:
                name_parts = transformed["name"].split("_", 1)
                transformed["first_name"] = name_parts[0] if len(name_parts) > 0 else "Unknown"
                transformed["last_name"] = name_parts[1] if len(name_parts) > 1 else "Unknown"
                del transformed["name"]
            
            # Add default preferences
            transformed["preferences"] = {
                "newsletter": False,
                "marketing": False,
                "language": "en"
            }
        
        elif from_version == "1.1" and to_version == "2.0":
            # Split name into first_name and last_name
            if "name" in transformed:
                name_parts = transformed["name"].split("_", 1)
                transformed["first_name"] = name_parts[0] if len(name_parts) > 0 else "Unknown"
                transformed["last_name"] = name_parts[1] if len(name_parts) > 1 else "Unknown"
                del transformed["name"]
            
            # Add default preferences
            transformed["preferences"] = {
                "newsletter": False,
                "marketing": False,
                "language": "en"
            }
        
        elif from_version == "2.0" and to_version == "2.1":
            # Add default status
            if "status" not in transformed:
                transformed["status"] = "active"
        
        # Remove fields that don't exist in target schema
        target_fields = set(self.schema_versions[to_version].schema.keys())
        fields_to_remove = [field for field in transformed.keys() if field not in target_fields]
        
        for field in fields_to_remove:
            migration_results["data_loss"].append({
                "field": field,
                "value": transformed[field]
            })
            del transformed[field]
        
        return transformed
    
    def _validate_record(self, record: Dict[str, Any], schema: Dict[str, Any]) -> Dict[str, Any]:
        """Validate a record against a schema using multiple validators"""
        validation_result = {
            "valid": True,
            "errors": []
        }
        
        # Try JSON Schema validation
        try:
            validate(instance=record, schema=schema)
        except ValidationError as e:
            validation_result["valid"] = False
            validation_result["errors"].append(f"JSON Schema: {str(e)}")
        
        # Try Cerberus validation
        try:
            validator = Validator(schema)
            if not validator.validate(record):
                validation_result["valid"] = False
                validation_result["errors"].extend(validator.errors)
        except Exception as e:
            validation_result["errors"].append(f"Cerberus: {str(e)}")
        
        return validation_result
    
    def generate_migration_report(self, compatibility_result: Dict[str, Any], migration_result: Dict[str, Any]) -> str:
        """Generate a comprehensive migration report"""
        report = f"""
=== SCHEMA MIGRATION REPORT ===
Generated: {datetime.now().isoformat()}

MIGRATION OVERVIEW:
- From Version: {compatibility_result['from_version']}
- To Version: {compatibility_result['to_version']}
- Compatibility Score: {compatibility_result['compatibility_score']}/100

SCHEMA CHANGES:
- Added Fields: {len(compatibility_result['changes']['added_fields'])}
- Removed Fields: {len(compatibility_result['changes']['removed_fields'])}
- Modified Fields: {len(compatibility_result['changes']['modified_fields'])}

BREAKING CHANGES ({len(compatibility_result['breaking_changes'])}):
"""
        
        for change in compatibility_result['breaking_changes']:
            report += f"❌ {change}\n"
        
        report += f"""
SAFE CHANGES ({len(compatibility_result['safe_changes'])}):
"""
        
        for change in compatibility_result['safe_changes']:
            report += f"✅ {change}\n"
        
        report += f"""
DATA MIGRATION RESULTS:
- Total Records: {migration_result['total_records']}
- Successful: {migration_result['successful_migrations']}
- Failed: {migration_result['failed_migrations']}
- Success Rate: {migration_result['success_rate']}%

RECOMMENDATIONS:
"""
        
        for recommendation in compatibility_result['recommendations']:
            report += f"- {recommendation}\n"
        
        if migration_result['failed_migrations'] > 0:
            report += f"\n⚠️  MIGRATION ISSUES DETECTED:\n"
            for error in migration_result['migration_errors'][:5]:  # Show first 5 errors
                if 'errors' in error:
                    report += f"  Record {error['record_index']}: {error['errors']}\n"
                else:
                    report += f"  Record {error['record_index']}: {error['error']}\n"
        
        return report
    
    def save_results(self, filename: str = "schema_evolution_results.json"):
        """Save all test results to JSON file"""
        results = {
            "compatibility_results": self.compatibility_results,
            "test_data_summary": {version: len(data) for version, data in self.test_data.items()},
            "schema_versions": {version: {
                "fields": len(schema.schema),
                "created_at": schema.created_at.isoformat(),
                "metadata": schema.metadata
            } for version, schema in self.schema_versions.items()}
        }
        
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        logger.info(f"Results saved to {filename}")

def main():
    """Main execution function demonstrating schema evolution testing"""
    print("🚀 Starting Schema Evolution Testing Demo")
    print("=" * 50)
    
    # Initialize tester
    tester = SchemaEvolutionTester()
    
    # Create sample schemas
    print("📋 Creating sample schema versions...")
    tester.create_sample_schemas()
    
    # Generate test data for each version
    print("\n📊 Generating test data for each schema version...")
    for version in tester.schema_versions.keys():
        tester.generate_test_data(version, num_records=50)
    
    # Test compatibility between versions
    print("\n🔍 Testing schema compatibility...")
    version_pairs = [
        ("1.0", "1.1"),
        ("1.1", "2.0"),
        ("2.0", "2.1"),
        ("1.0", "2.1")  # Major version jump
    ]
    
    for from_ver, to_ver in version_pairs:
        print(f"\nTesting compatibility: {from_ver} -> {to_ver}")
        compatibility_result = tester.test_schema_compatibility(from_ver, to_ver)
        print(f"Compatibility Score: {compatibility_result['compatibility_score']}/100")
        
        # Test data migration
        migration_result = tester.test_data_migration(from_ver, to_ver)
        print(f"Migration Success Rate: {migration_result['success_rate']}%")
        
        # Generate and display report
        report = tester.generate_migration_report(compatibility_result, migration_result)
        print("\n" + "="*60)
        print(report)
    
    # Save results
    tester.save_results()
    
    print("\n✅ Schema Evolution Testing Demo Completed!")
    print("Results saved to schema_evolution_results.json")

if __name__ == "__main__":
    main()
