#!/usr/bin/env python3
"""
Simplified Data Quality Validator
Demonstrates data quality validation without external dependencies
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime
import logging
from typing import Dict, List, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleDataValidator:
    def __init__(self):
        """Initialize the Simple Data Validator"""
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
            'income': np.random.randint(20000, 150000, n_records).astype(object),  # Convert to object to allow None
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
        
        validation_results = []
        
        # Column existence checks
        required_columns = ['customer_id', 'name', 'email', 'age', 'income', 'registration_date', 'status', 'score']
        for col in required_columns:
            if col in df.columns:
                validation_results.append({
                    'test': f'Column {col} exists',
                    'success': True,
                    'details': f'Column {col} found'
                })
            else:
                validation_results.append({
                    'test': f'Column {col} exists',
                    'success': False,
                    'details': f'Column {col} missing'
                })
        
        # Data type validations
        type_checks = [
            ('customer_id', 'int64'),
            ('name', 'object'),
            ('age', 'int64'),
            ('income', 'object'),  # Contains None
            ('registration_date', 'datetime64[ns]'),
            ('status', 'object'),
            ('score', 'float64')
        ]
        
        for col, expected_type in type_checks:
            if col in df.columns:
                actual_type = str(df[col].dtype)
                if actual_type == expected_type:
                    validation_results.append({
                        'test': f'Column {col} type check',
                        'success': True,
                        'details': f'Expected {expected_type}, got {actual_type}'
                    })
                else:
                    validation_results.append({
                        'test': f'Column {col} type check',
                        'success': False,
                        'details': f'Expected {expected_type}, got {actual_type}'
                    })
        
        # Value range validations
        if 'age' in df.columns:
            valid_ages = df['age'].between(0, 120)
            invalid_count = (~valid_ages).sum()
            if invalid_count == 0:
                validation_results.append({
                    'test': 'Age range validation',
                    'success': True,
                    'details': 'All ages are within valid range (0-120)'
                })
            else:
                validation_results.append({
                    'test': 'Age range validation',
                    'success': False,
                    'details': f'{invalid_count} ages outside valid range (0-120)'
                })
        
        if 'income' in df.columns:
            valid_incomes = df['income'].notna() & (df['income'] >= 0)
            invalid_count = (~valid_incomes).sum()
            if invalid_count == 0:
                validation_results.append({
                    'test': 'Income validation',
                    'success': True,
                    'details': 'All incomes are valid (non-negative)'
                })
            else:
                validation_results.append({
                    'test': 'Income validation',
                    'success': False,
                    'details': f'{invalid_count} invalid incomes'
                })
        
        # Uniqueness checks
        if 'customer_id' in df.columns:
            unique_count = df['customer_id'].nunique()
            total_count = len(df)
            if unique_count == total_count:
                validation_results.append({
                    'test': 'Customer ID uniqueness',
                    'success': True,
                    'details': 'All customer IDs are unique'
                })
            else:
                validation_results.append({
                    'test': 'Customer ID uniqueness',
                    'success': False,
                    'details': f'{total_count - unique_count} duplicate customer IDs'
                })
        
        # Pattern validations
        if 'email' in df.columns:
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            valid_emails = df['email'].str.match(email_pattern, na=False)
            invalid_count = (~valid_emails).sum()
            if invalid_count == 0:
                validation_results.append({
                    'test': 'Email format validation',
                    'success': True,
                    'details': 'All emails have valid format'
                })
            else:
                validation_results.append({
                    'test': 'Email format validation',
                    'success': False,
                    'details': f'{invalid_count} emails have invalid format'
                })
        
        # Categorical value checks
        if 'status' in df.columns:
            valid_statuses = ['active', 'inactive', 'pending']
            invalid_statuses = df[~df['status'].isin(valid_statuses)]
            if len(invalid_statuses) == 0:
                validation_results.append({
                    'test': 'Status value validation',
                    'success': True,
                    'details': 'All status values are valid'
                })
            else:
                validation_results.append({
                    'test': 'Status value validation',
                    'success': False,
                    'details': f'{len(invalid_statuses)} invalid status values'
                })
        
        # Completeness checks
        for col in ['customer_id', 'name', 'email']:
            if col in df.columns:
                null_count = df[col].isnull().sum()
                if null_count == 0:
                    validation_results.append({
                        'test': f'{col} completeness',
                        'success': True,
                        'details': f'No null values in {col}'
                    })
                else:
                    validation_results.append({
                        'test': f'{col} completeness',
                        'success': False,
                        'details': f'{null_count} null values in {col}'
                    })
        
        # Statistical validations
        if 'age' in df.columns:
            mean_age = df['age'].mean()
            if 40 <= mean_age <= 60:
                validation_results.append({
                    'test': 'Age mean validation',
                    'success': True,
                    'details': f'Mean age {mean_age:.1f} is within expected range (40-60)'
                })
            else:
                validation_results.append({
                    'test': 'Age mean validation',
                    'success': False,
                    'details': f'Mean age {mean_age:.1f} is outside expected range (40-60)'
                })
        
        if 'score' in df.columns:
            mean_score = df['score'].mean()
            if 70 <= mean_score <= 80:
                validation_results.append({
                    'test': 'Score mean validation',
                    'success': True,
                    'details': f'Mean score {mean_score:.1f} is within expected range (70-80)'
                })
            else:
                validation_results.append({
                    'test': 'Score mean validation',
                    'success': False,
                    'details': f'Mean score {mean_score:.1f} is outside expected range (70-80)'
                })
        
        # Outlier detection
        if 'score' in df.columns:
            q1 = df['score'].quantile(0.25)
            q3 = df['score'].quantile(0.75)
            iqr = q3 - q1
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            
            outliers = df[(df['score'] < lower_bound) | (df['score'] > upper_bound)]
            if len(outliers) == 0:
                validation_results.append({
                    'test': 'Score outlier detection',
                    'success': True,
                    'details': 'No outliers detected in scores'
                })
            else:
                validation_results.append({
                    'test': 'Score outlier detection',
                    'success': False,
                    'details': f'{len(outliers)} outliers detected in scores'
                })
        
        # Calculate overall success rate
        successful_validations = sum(1 for r in validation_results if r['success'])
        total_validations = len(validation_results)
        success_rate = (successful_validations / total_validations) * 100
        
        validation_summary = {
            'timestamp': datetime.now().isoformat(),
            'total_validations': total_validations,
            'successful_validations': successful_validations,
            'failed_validations': total_validations - successful_validations,
            'success_rate': round(success_rate, 2),
            'results': validation_results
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
            report += f"{status} {result['test']}\n"
            report += f"    Details: {result['details']}\n"
        
        return report
    
    def save_results(self, filename: str = "validation_results.json"):
        """Save validation results to JSON file"""
        with open(filename, 'w') as f:
            json.dump(self.validation_results, f, indent=2, default=str)
        logger.info(f"Results saved to {filename}")

def main():
    """Main execution function"""
    print("🚀 Starting Simplified Data Quality Validation Demo")
    print("=" * 50)
    
    # Initialize validator
    validator = SimpleDataValidator()
    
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
    
    print("\n✅ Simplified Data Quality Validation Demo Completed!")
    print("Results saved to validation_results.json")

if __name__ == "__main__":
    main()
