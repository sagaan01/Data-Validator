#!/usr/bin/env python3
"""
Data Quality Validation using Great Expectations
Handles the most common ETL testing pain point: Data Quality Validation
"""

import great_expectations as ge
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import logging
from typing import Dict, List, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataQualityValidator:
    def __init__(self, data_source: str = "pandas"):
        """
        Initialize the Data Quality Validator
        
        Args:
            data_source: Type of data source ("pandas", "postgresql", "mongodb")
        """
        self.data_source = data_source
        self.context = ge.get_context()
        self.validation_results = []
        
    def create_sample_data(self) -> pd.DataFrame:
        """Create sample ETL data for demonstration"""
        np.random.seed(42)
        
        # Simulate customer data
        n_records = 1000
        data = {
            'customer_id': range(1, n_records + 1),
            'name': [f'Customer_{i}' for i in range(1, n_records + 1)],
            'email': [f'customer_{i}@example.com' for i in range(1, n_records + 1)],
            'age': np.random.randint(18, 80, n_records),
            'income': np.random.randint(20000, 150000, n_records),
            'registration_date': pd.date_range('2020-01-01', periods=n_records, freq='D'),
            'status': np.random.choice(['active', 'inactive', 'pending'], n_records),
            'score': np.random.normal(75, 15, n_records)
        }
        
        # Introduce some data quality issues
        data['age'][100] = -5  # Invalid age
        data['email'][200] = 'invalid-email'  # Invalid email
        data['income'][300] = None  # Missing value
        data['score'][400] = 999999  # Outlier
        
        return pd.DataFrame(data)
    
    def validate_data_quality(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Run comprehensive data quality validation"""
        logger.info("Starting data quality validation...")
        
        # Convert to Great Expectations DataFrame
        ge_df = ge.from_pandas(df)
        
        # Define expectations
        expectations = [
            # Column existence and type checks
            ge_df.expect_column_to_exist("customer_id"),
            ge_df.expect_column_to_exist("name"),
            ge_df.expect_column_to_exist("email"),
            ge_df.expect_column_to_exist("age"),
            ge_df.expect_column_to_exist("income"),
            ge_df.expect_column_to_exist("registration_date"),
            ge_df.expect_column_to_exist("status"),
            ge_df.expect_column_to_exist("score"),
            
            # Data type validations
            ge_df.expect_column_values_to_be_of_type("customer_id", "int64"),
            ge_df.expect_column_values_to_be_of_type("name", "object"),
            ge_df.expect_column_values_to_be_of_type("age", "int64"),
            ge_df.expect_column_values_to_be_of_type("income", "object"),  # Contains None
            ge_df.expect_column_values_to_be_of_type("registration_date", "datetime64[ns]"),
            ge_df.expect_column_values_to_be_of_type("status", "object"),
            ge_df.expect_column_values_to_be_of_type("score", "float64"),
            
            # Value range validations
            ge_df.expect_column_values_to_be_between("age", 0, 120),
            ge_df.expect_column_values_to_be_between("income", 0, 1000000),
            ge_df.expect_column_values_to_be_between("score", 0, 100),
            
            # Uniqueness checks
            ge_df.expect_column_values_to_be_unique("customer_id"),
            ge_df.expect_column_values_to_be_unique("email"),
            
            # Pattern validations
            ge_df.expect_column_values_to_match_regex("email", r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"),
            
            # Categorical value checks
            ge_df.expect_column_values_to_be_in_set("status", ["active", "inactive", "pending"]),
            
            # Completeness checks
            ge_df.expect_column_values_to_not_be_null("customer_id"),
            ge_df.expect_column_values_to_not_be_null("name"),
            ge_df.expect_column_values_to_not_be_null("email"),
            
            # Statistical validations
            ge_df.expect_column_mean_to_be_between("age", 40, 60),
            ge_df.expect_column_mean_to_be_between("score", 70, 80),
            
            # Outlier detection
            ge_df.expect_column_values_to_be_between("score", 0, 100),
        ]
        
        # Run validations
        results = []
        for expectation in expectations:
            try:
                result = expectation
                results.append({
                    'expectation': expectation.expectation_type,
                    'success': result.success,
                    'details': result.result
                })
            except Exception as e:
                logger.error(f"Error running expectation {expectation.expectation_type}: {e}")
                results.append({
                    'expectation': expectation.expectation_type,
                    'success': False,
                    'error': str(e)
                })
        
        # Calculate overall success rate
        successful_validations = sum(1 for r in results if r['success'])
        total_validations = len(results)
        success_rate = (successful_validations / total_validations) * 100
        
        validation_summary = {
            'timestamp': datetime.now().isoformat(),
            'total_validations': total_validations,
            'successful_validations': successful_validations,
            'failed_validations': total_validations - successful_validations,
            'success_rate': round(success_rate, 2),
            'results': results
        }
        
        self.validation_results.append(validation_summary)
        logger.info(f"Validation completed. Success rate: {success_rate:.2f}%")
        
        return validation_summary
    
    def generate_report(self, validation_summary: Dict[str, Any]) -> str:
        """Generate a human-readable validation report"""
        report = f"""
=== DATA QUALITY VALIDATION REPORT ===
Generated: {validation_summary['timestamp']}

SUMMARY:
- Total Validations: {validation_summary['total_validations']}
- Successful: {validation_summary['successful_validations']}
- Failed: {validation_summary['failed_validations']}
- Success Rate: {validation_summary['success_rate']}%

DETAILED RESULTS:
"""
        
        for result in validation_summary['results']:
            status = "✅ PASS" if result['success'] else "❌ FAIL"
            report += f"{status} {result['expectation']}\n"
            
            if not result['success'] and 'details' in result:
                report += f"    Details: {result['details']}\n"
            elif not result['success'] and 'error' in result:
                report += f"    Error: {result['error']}\n"
        
        return report
    
    def save_results(self, filename: str = "validation_results.json"):
        """Save validation results to JSON file"""
        with open(filename, 'w') as f:
            json.dump(self.validation_results, f, indent=2, default=str)
        logger.info(f"Results saved to {filename}")

def main():
    """Main execution function"""
    print("🚀 Starting Data Quality Validation Demo")
    print("=" * 50)
    
    # Initialize validator
    validator = DataQualityValidator()
    
    # Create sample data
    print("📊 Creating sample ETL data...")
    sample_data = validator.create_sample_data()
    print(f"Created {len(sample_data)} sample records")
    
    # Run validation
    print("\n🔍 Running data quality validation...")
    validation_summary = validator.validate_data_quality(sample_data)
    
    # Generate and display report
    print("\n📋 Validation Report:")
    report = validator.generate_report(validation_summary)
    print(report)
    
    # Save results
    validator.save_results()
    
    print("\n✅ Data Quality Validation Demo Completed!")
    print("Results saved to validation_results.json")

if __name__ == "__main__":
    main()
