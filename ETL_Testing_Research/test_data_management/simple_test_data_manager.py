#!/usr/bin/env python3
"""
Simplified Test Data Management Framework
Demonstrates test data management capabilities without external dependencies
"""

import json
import random
import string
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np
import logging
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleTestDataManager:
    def __init__(self):
        """Initialize the Simple Test Data Manager"""
        self.generated_data = {}
        self.data_schemas = {}
        
    def define_data_schema(self, schema_name: str, schema_definition: Dict[str, Any]):
        """Define a data schema for test data generation"""
        self.data_schemas[schema_name] = schema_definition
        logger.info(f"Schema '{schema_name}' defined with {len(schema_definition)} fields")
    
    def generate_synthetic_data(self, 
                               schema_name: str, 
                               num_records: int = 1000,
                               seed: Optional[int] = None) -> pd.DataFrame:
        """Generate synthetic test data based on defined schema"""
        if schema_name not in self.data_schemas:
            raise ValueError(f"Schema '{schema_name}' not found")
        
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed)
        
        schema = self.data_schemas[schema_name]
        data = {}
        
        for field_name, field_config in schema.items():
            field_type = field_config.get('type', 'string')
            field_options = field_config.get('options', {})
            
            if field_type == 'string':
                if 'choices' in field_options:
                    data[field_name] = [random.choice(field_options['choices']) for _ in range(num_records)]
                else:
                    data[field_name] = [f'Value_{i+1}' for i in range(num_records)]
            
            elif field_type == 'integer':
                min_val = field_options.get('min', 0)
                max_val = field_options.get('max', 100)
                data[field_name] = np.random.randint(min_val, max_val + 1, num_records)
            
            elif field_type == 'float':
                min_val = field_options.get('min', 0.0)
                max_val = field_options.get('max', 1000.0)
                data[field_name] = np.random.uniform(min_val, max_val, num_records)
            
            elif field_type == 'date':
                start_date = field_options.get('start_date', '2020-01-01')
                end_date = field_options.get('end_date', '2023-12-31')
                start = datetime.strptime(start_date, '%Y-%m-%d')
                end = datetime.strptime(end_date, '%Y-%m-%d')
                date_range = (end - start).days
                random_days = np.random.randint(0, date_range, num_records)
                data[field_name] = [start + timedelta(days=int(days)) for days in random_days]
            
            elif field_type == 'email':
                data[field_name] = [f'user_{i+1}@example.com' for i in range(num_records)]
            
            elif field_type == 'phone':
                data[field_name] = [f'+1-555-{str(i+1).zfill(3)}-{str(i+1).zfill(4)}' for i in range(num_records)]
            
            elif field_type == 'boolean':
                data[field_name] = np.random.choice([True, False], num_records)
            
            elif field_type == 'uuid':
                data[field_name] = [f'uuid-{i+1:06d}' for i in range(num_records)]
        
        df = pd.DataFrame(data)
        self.generated_data[schema_name] = df
        logger.info(f"Generated {num_records} records for schema '{schema_name}'")
        return df
    
    def create_data_subset(self, 
                           df: pd.DataFrame, 
                           strategy: str = "random",
                           **kwargs) -> pd.DataFrame:
        """Create a subset of data using different strategies"""
        total_records = len(df)
        
        if strategy == "random":
            subset_size = kwargs.get('size', total_records // 10)
            subset_size = min(subset_size, total_records)
            return df.sample(n=subset_size, random_state=kwargs.get('seed', 42))
        
        elif strategy == "percentage":
            percentage = kwargs.get('percentage', 10) / 100
            subset_size = int(total_records * percentage)
            return df.sample(n=subset_size, random_state=kwargs.get('seed', 42))
        
        elif strategy == "time_based":
            date_column = kwargs.get('date_column')
            if date_column not in df.columns:
                raise ValueError(f"Date column '{date_column}' not found")
            
            days_back = kwargs.get('days_back', 30)
            cutoff_date = df[date_column].max() - timedelta(days=days_back)
            return df[df[date_column] >= cutoff_date]
        
        elif strategy == "condition_based":
            condition = kwargs.get('condition')
            if condition is None:
                raise ValueError("Condition must be provided for condition-based subsetting")
            
            return df.query(condition)
        
        else:
            raise ValueError(f"Unknown subset strategy: {strategy}")
    
    def apply_data_masking(self, 
                           df: pd.DataFrame, 
                           masking_rules: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
        """Apply data masking to sensitive fields"""
        masked_df = df.copy()
        
        for column, rule in masking_rules.items():
            if column not in masked_df.columns:
                logger.warning(f"Column '{column}' not found for masking")
                continue
            
            mask_type = rule.get('type', 'hash')
            
            if mask_type == 'hash':
                # Simple hash-like masking
                masked_df[column] = masked_df[column].astype(str).apply(
                    lambda x: f"MASKED_{hash(x) % 10000:04d}"
                )
            
            elif mask_type == 'replace':
                # Replace with static value
                replacement = rule.get('replacement', '***MASKED***')
                masked_df[column] = replacement
            
            elif mask_type == 'partial':
                # Show only part of the value
                show_chars = rule.get('show_chars', 3)
                masked_df[column] = masked_df[column].astype(str).apply(
                    lambda x: x[:show_chars] + '*' * (len(x) - show_chars) if len(x) > show_chars else x
                )
            
            elif mask_type == 'random':
                # Replace with random values of same type
                if masked_df[column].dtype == 'object':
                    masked_df[column] = [f'RANDOM_{i+1}' for i in range(len(masked_df))]
                elif masked_df[column].dtype in ['int64', 'int32']:
                    masked_df[column] = np.random.randint(1000, 9999, len(masked_df))
                elif masked_df[column].dtype in ['float64', 'float32']:
                    masked_df[column] = np.random.uniform(100.0, 999.0, len(masked_df))
        
        logger.info(f"Applied masking to {len(masking_rules)} columns")
        return masked_df
    
    def create_test_scenarios(self, 
                             base_df: pd.DataFrame,
                             scenarios: List[Dict[str, Any]]) -> Dict[str, pd.DataFrame]:
        """Create different test scenarios from base data"""
        test_scenarios = {}
        
        for scenario in scenarios:
            scenario_name = scenario['name']
            scenario_config = scenario['config']
            
            # Create subset based on scenario
            subset_df = self.create_data_subset(base_df, **scenario_config.get('subset', {}))
            
            # Apply masking if specified
            if 'masking' in scenario_config:
                subset_df = self.apply_data_masking(subset_df, scenario_config['masking'])
            
            # Apply transformations if specified
            if 'transformations' in scenario_config:
                for transform in scenario_config['transformations']:
                    transform_type = transform['type']
                    
                    if transform_type == 'add_noise':
                        column = transform['column']
                        noise_level = transform.get('noise_level', 0.1)
                        if column in subset_df.columns and subset_df[column].dtype in ['float64', 'float32']:
                            noise = np.random.normal(0, noise_level * subset_df[column].std(), len(subset_df))
                            subset_df[column] = subset_df[column] + noise
                    
                    elif transform_type == 'introduce_errors':
                        column = transform['column']
                        error_rate = transform.get('error_rate', 0.05)
                        error_type = transform.get('error_type', 'null')
                        
                        if column in subset_df.columns:
                            num_errors = int(len(subset_df) * error_rate)
                            error_indices = np.random.choice(len(subset_df), num_errors, replace=False)
                            
                            if error_type == 'null':
                                subset_df.iloc[error_indices, subset_df.columns.get_loc(column)] = None
                            elif error_type == 'outlier':
                                if subset_df[column].dtype in ['float64', 'float32']:
                                    subset_df.iloc[error_indices, subset_df.columns.get_loc(column)] = subset_df[column].mean() + 10 * subset_df[column].std()
                    
                    elif transform_type == 'duplicate_records':
                        duplicate_rate = transform.get('duplicate_rate', 0.1)
                        num_duplicates = int(len(subset_df) * duplicate_rate)
                        
                        if num_duplicates > 0:
                            duplicate_indices = np.random.choice(len(subset_df), num_duplicates, replace=True)
                            duplicates = subset_df.iloc[duplicate_indices].copy()
                            subset_df = pd.concat([subset_df, duplicates], ignore_index=True)
            
            test_scenarios[scenario_name] = subset_df
            logger.info(f"Created test scenario '{scenario_name}' with {len(subset_df)} records")
        
        return test_scenarios
    
    def export_test_data(self, 
                         data: Dict[str, pd.DataFrame], 
                         format: str = "csv",
                         output_dir: str = "test_data_output"):
        """Export test data to various formats"""
        os.makedirs(output_dir, exist_ok=True)
        
        for name, df in data.items():
            if format.lower() == "csv":
                output_path = os.path.join(output_dir, f"{name}.csv")
                df.to_csv(output_path, index=False)
                logger.info(f"Exported {name} to {output_path}")
            
            elif format.lower() == "json":
                output_path = os.path.join(output_dir, f"{name}.json")
                df.to_json(output_path, orient='records', indent=2)
                logger.info(f"Exported {name} to {output_path}")
        
        logger.info(f"All data exported to {output_dir}/")
    
    def save_configuration(self, filename: str = "test_data_config.json"):
        """Save the current configuration to a JSON file"""
        config = {
            'schemas': self.data_schemas,
            'generated_data_summary': {name: len(df) for name, df in self.generated_data.items()}
        }
        
        with open(filename, 'w') as f:
            json.dump(config, f, indent=2, default=str)
        
        logger.info(f"Configuration saved to {filename}")

def main():
    """Main execution function demonstrating test data management capabilities"""
    print("🚀 Starting Simplified Test Data Management Demo")
    print("=" * 50)
    
    # Initialize manager
    manager = SimpleTestDataManager()
    
    # Define customer data schema
    customer_schema = {
        'customer_id': {'type': 'integer', 'options': {'min': 1, 'max': 999999}},
        'first_name': {'type': 'string'},
        'last_name': {'type': 'string'},
        'email': {'type': 'email'},
        'phone': {'type': 'phone'},
        'date_of_birth': {'type': 'date', 'options': {'start_date': '1960-01-01', 'end_date': '2005-12-31'}},
        'income': {'type': 'float', 'options': {'min': 20000, 'max': 200000}},
        'credit_score': {'type': 'integer', 'options': {'min': 300, 'max': 850}},
        'status': {'type': 'string', 'options': {'choices': ['active', 'inactive', 'suspended']}},
        'registration_date': {'type': 'date', 'options': {'start_date': '2020-01-01', 'end_date': '2023-12-31'}}
    }
    
    manager.define_data_schema('customer', customer_schema)
    
    # Generate synthetic data
    print("📊 Generating synthetic customer data...")
    customer_data = manager.generate_synthetic_data('customer', num_records=5000, seed=42)
    print(f"Generated {len(customer_data)} customer records")
    
    # Create test scenarios
    print("\n🔧 Creating test scenarios...")
    test_scenarios = [
        {
            'name': 'small_dataset',
            'config': {
                'subset': {'strategy': 'percentage', 'percentage': 10},
                'masking': {
                    'email': {'type': 'hash'},
                    'phone': {'type': 'partial', 'show_chars': 4},
                    'income': {'type': 'random'},
                    'credit_score': {'type': 'random'}
                }
            }
        },
        {
            'name': 'error_injection',
            'config': {
                'subset': {'strategy': 'percentage', 'percentage': 20},
                'transformations': [
                    {
                        'type': 'introduce_errors',
                        'column': 'email',
                        'error_rate': 0.1,
                        'error_type': 'null'
                    },
                    {
                        'type': 'add_noise',
                        'column': 'income',
                        'noise_level': 0.05
                    }
                ]
            }
        },
        {
            'name': 'duplicate_testing',
            'config': {
                'subset': {'strategy': 'random', 'size': 1000},
                'transformations': [
                    {
                        'type': 'duplicate_records',
                        'duplicate_rate': 0.15
                    }
                ]
            }
        }
    ]
    
    scenarios = manager.create_test_scenarios(customer_data, test_scenarios)
    
    # Display scenario information
    print("\n📋 Test Scenarios Created:")
    for name, df in scenarios.items():
        print(f"- {name}: {len(df)} records")
    
    # Export test data
    print("\n💾 Exporting test data...")
    manager.export_test_data(scenarios, format='csv')
    
    # Save configuration
    manager.save_configuration()
    
    print("\n✅ Simplified Test Data Management Demo Completed!")
    print("Generated data and configuration files saved")

if __name__ == "__main__":
    main()
