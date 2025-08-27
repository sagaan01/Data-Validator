#!/usr/bin/env python3
"""
Simple ETL Performance Testing Framework
Simplified version for immediate execution
"""

import time
import json
import random
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
import matplotlib.pyplot as plt

class SimpleETLPerformanceTester:
    """Simplified ETL Performance Testing Framework"""
    
    def __init__(self):
        self.results = []
        self.output_dir = Path("performance_results")
        self.output_dir.mkdir(exist_ok=True)
        
    def create_sample_etl_data(self, size: str = "medium") -> pd.DataFrame:
        """Create sample ETL data with different sizes"""
        size_map = {
            "small": 1000,
            "medium": 5000,
            "large": 25000
        }
        
        n_records = size_map.get(size, 5000)
        
        # Generate realistic ETL data
        data = {
            'transaction_id': range(1, n_records + 1),
            'customer_id': np.random.randint(1, 10001, n_records),
            'product_id': np.random.randint(1, 1001, n_records),
            'amount': np.random.uniform(10.0, 1000.0, n_records),
            'quantity': np.random.randint(1, 11, n_records),
            'timestamp': pd.date_range('2023-01-01', periods=n_records, freq='S'),
            'status': np.random.choice(['pending', 'completed', 'failed'], n_records),
            'region': np.random.choice(['US', 'EU', 'APAC'], n_records)
        }
        
        return pd.DataFrame(data)
    
    def simulate_etl_transformation(self, df: pd.DataFrame, complexity: str = "medium") -> pd.DataFrame:
        """Simulate ETL transformation with different complexity levels"""
        start_time = time.time()
        
        # Apply transformations based on complexity
        if complexity == "simple":
            # Basic transformations
            df['total_amount'] = df['amount'] * df['quantity']
            df['is_high_value'] = df['total_amount'] > 500
            
        elif complexity == "medium":
            # Medium complexity transformations
            df['total_amount'] = df['amount'] * df['quantity']
            df['is_high_value'] = df['total_amount'] > 500
            df['customer_segment'] = df['total_amount'].apply(
                lambda x: 'premium' if x > 1000 else 'standard' if x > 500 else 'basic'
            )
            df['processing_fee'] = df['total_amount'] * 0.02
            
        else:  # complex
            # Complex transformations
            df['total_amount'] = df['amount'] * df['quantity']
            df['is_high_value'] = df['total_amount'] > 500
            df['customer_segment'] = df['total_amount'].apply(
                lambda x: 'premium' if x > 1000 else 'standard' if x > 500 else 'basic'
            )
            df['processing_fee'] = df['total_amount'] * 0.02
            df['regional_multiplier'] = df['region'].map({'US': 1.0, 'EU': 1.1, 'APAC': 1.2})
            df['final_amount'] = df['total_amount'] * df['regional_multiplier']
            df['risk_score'] = df['final_amount'].apply(
                lambda x: 'high' if x > 2000 else 'medium' if x > 1000 else 'low'
            )
        
        execution_time = time.time() - start_time
        return df, execution_time
    
    def run_performance_test(self, data_size: str, complexity: str, iterations: int = 3) -> dict:
        """Run performance test with specified parameters"""
        print(f"🔄 Running performance test: {data_size} data, {complexity} complexity")
        
        # Generate test data
        df = self.create_sample_etl_data(data_size)
        print(f"   📊 Generated {len(df)} records")
        
        # Run multiple iterations
        execution_times = []
        memory_usage = []
        
        for i in range(iterations):
            print(f"   ⚡ Iteration {i+1}/{iterations}")
            
            # Measure execution time
            start_time = time.time()
            transformed_df, transform_time = self.simulate_etl_transformation(df, complexity)
            total_time = time.time() - start_time
            
            execution_times.append(total_time)
            memory_usage.append(len(transformed_df) * len(transformed_df.columns) * 8)  # Rough memory estimate
            
            print(f"      ⏱️  Transform time: {transform_time:.4f}s, Total time: {total_time:.4f}s")
        
        # Calculate statistics
        avg_execution_time = np.mean(execution_times)
        avg_memory_usage = np.mean(memory_usage)
        throughput = len(df) / avg_execution_time
        
        results = {
            'data_size': data_size,
            'complexity': complexity,
            'record_count': len(df),
            'iterations': iterations,
            'avg_execution_time': avg_execution_time,
            'avg_memory_usage_mb': avg_memory_usage / (1024 * 1024),
            'throughput_records_per_second': throughput,
            'execution_times': execution_times,
            'memory_usage': memory_usage
        }
        
        self.results.append(results)
        return results
    
    def run_load_test(self, max_records: int = 100000, step_size: int = 10000) -> list:
        """Run load test with increasing data sizes"""
        print(f"🚀 Running load test up to {max_records:,} records")
        
        load_results = []
        
        for size in range(step_size, max_records + 1, step_size):
            print(f"   📈 Testing with {size:,} records")
            
            # Create custom sized data
            df = self.create_sample_etl_data("medium")
            df = df.head(size)  # Truncate to desired size
            
            # Run transformation
            start_time = time.time()
            transformed_df, transform_time = self.simulate_etl_transformation(df, "medium")
            total_time = time.time() - start_time
            
            result = {
                'record_count': size,
                'execution_time': total_time,
                'throughput': size / total_time,
                'memory_usage_mb': (len(transformed_df) * len(transformed_df.columns) * 8) / (1024 * 1024)
            }
            
            load_results.append(result)
            print(f"      ✅ {size:,} records: {total_time:.4f}s, {result['throughput']:.0f} records/s")
        
        return load_results
    
    def generate_performance_report(self) -> dict:
        """Generate comprehensive performance report"""
        print("📊 Generating performance report...")
        
        if not self.results:
            return {"error": "No test results available"}
        
        # Calculate overall statistics
        total_tests = len(self.results)
        avg_execution_time = np.mean([r['avg_execution_time'] for r in self.results])
        avg_throughput = np.mean([r['throughput_records_per_second'] for r in self.results])
        
        # Performance summary by complexity
        complexity_stats = {}
        for result in self.results:
            complexity = result['complexity']
            if complexity not in complexity_stats:
                complexity_stats[complexity] = []
            complexity_stats[complexity].append(result)
        
        # Generate summary
        summary = {
            'test_summary': {
                'total_tests': total_tests,
                'avg_execution_time': avg_execution_time,
                'avg_throughput': avg_throughput,
                'test_timestamp': datetime.now().isoformat()
            },
            'complexity_analysis': {},
            'detailed_results': self.results
        }
        
        # Analyze by complexity
        for complexity, results in complexity_stats.items():
            avg_time = np.mean([r['avg_execution_time'] for r in results])
            avg_throughput = np.mean([r['throughput_records_per_second'] for r in results])
            
            summary['complexity_analysis'][complexity] = {
                'test_count': len(results),
                'avg_execution_time': avg_time,
                'avg_throughput': avg_throughput
            }
        
        return summary
    
    def plot_performance_metrics(self, load_results: list = None):
        """Create performance visualization charts"""
        try:
            print("📈 Generating performance charts...")
            
            if load_results:
                # Load test visualization
                fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))
                
                # Throughput vs Records
                ax1.plot([r['record_count'] for r in load_results], 
                        [r['throughput'] for r in load_results], 'b-o')
                ax1.set_xlabel('Number of Records')
                ax1.set_ylabel('Throughput (records/second)')
                ax1.set_title('Throughput vs Data Size')
                ax1.grid(True)
                
                # Execution Time vs Records
                ax2.plot([r['record_count'] for r in load_results], 
                        [r['execution_time'] for r in load_results], 'r-o')
                ax2.set_xlabel('Number of Records')
                ax2.set_ylabel('Execution Time (seconds)')
                ax2.set_title('Execution Time vs Data Size')
                ax2.grid(True)
                
                # Memory Usage vs Records
                ax3.plot([r['record_count'] for r in load_results], 
                        [r['memory_usage_mb'] for r in load_results], 'g-o')
                ax3.set_xlabel('Number of Records')
                ax3.set_ylabel('Memory Usage (MB)')
                ax3.set_title('Memory Usage vs Data Size')
                ax3.grid(True)
                
                # Performance comparison by complexity
                if self.results:
                    complexities = list(set([r['complexity'] for r in self.results]))
                    avg_times = []
                    for comp in complexities:
                        comp_results = [r for r in self.results if r['complexity'] == comp]
                        avg_times.append(np.mean([r['avg_execution_time'] for r in comp_results]))
                    
                    ax4.bar(complexities, avg_times, color=['skyblue', 'lightcoral', 'lightgreen'])
                    ax4.set_xlabel('Complexity Level')
                    ax4.set_ylabel('Average Execution Time (seconds)')
                    ax4.set_title('Performance by Complexity Level')
                    ax4.grid(True, axis='y')
                
                plt.tight_layout()
                plt.savefig(self.output_dir / 'performance_metrics.png', dpi=300, bbox_inches='tight')
                print(f"   📊 Charts saved to {self.output_dir / 'performance_metrics.png'}")
                
            else:
                # Basic results visualization
                fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
                
                # Execution time by complexity
                complexities = list(set([r['complexity'] for r in self.results]))
                avg_times = []
                for comp in complexities:
                    comp_results = [r for r in self.results if r['complexity'] == comp]
                    avg_times.append(np.mean([r['avg_execution_time'] for r in comp_results]))
                
                ax1.bar(complexities, avg_times, color=['skyblue', 'lightcoral', 'lightgreen'])
                ax1.set_xlabel('Complexity Level')
                ax1.set_ylabel('Average Execution Time (seconds)')
                ax1.set_title('Performance by Complexity Level')
                ax1.grid(True, axis='y')
                
                # Throughput by complexity
                avg_throughputs = []
                for comp in complexities:
                    comp_results = [r for r in self.results if r['complexity'] == comp]
                    avg_throughputs.append(np.mean([r['throughput_records_per_second'] for r in comp_results]))
                
                ax2.bar(complexities, avg_throughputs, color=['lightblue', 'salmon', 'lightgreen'])
                ax2.set_xlabel('Complexity Level')
                ax2.set_ylabel('Throughput (records/second)')
                ax2.set_title('Throughput by Complexity Level')
                ax2.grid(True, axis='y')
                
                plt.tight_layout()
                plt.savefig(self.output_dir / 'basic_performance_metrics.png', dpi=300, bbox_inches='tight')
                print(f"   📊 Charts saved to {self.output_dir / 'basic_performance_metrics.png'}")
                
        except Exception as e:
            print(f"   ⚠️  Chart generation failed: {e}")
    
    def save_results(self, filename: str = None):
        """Save test results to JSON file"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"performance_test_results_{timestamp}.json"
        
        filepath = self.output_dir / filename
        
        # Generate report
        report = self.generate_performance_report()
        
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"💾 Results saved to {filepath}")
        return filepath

def main():
    """Main execution function"""
    print("🚀 ETL Performance Testing Framework")
    print("=" * 50)
    
    # Initialize tester
    tester = SimpleETLPerformanceTester()
    
    # Run performance tests
    print("\n📊 Running Performance Tests...")
    
    # Test different data sizes and complexities
    test_configs = [
        ("small", "simple"),
        ("medium", "simple"),
        ("small", "medium"),
        ("medium", "medium"),
        ("large", "simple"),
        ("medium", "complex")
    ]
    
    for data_size, complexity in test_configs:
        result = tester.run_performance_test(data_size, complexity)
        print(f"   ✅ {data_size.upper()} data, {complexity.upper()} complexity: "
              f"{result['avg_execution_time']:.4f}s avg, "
              f"{result['throughput_records_per_second']:.0f} records/s")
    
    # Run load test
    print("\n🚀 Running Load Test...")
    load_results = tester.run_load_test(max_records=50000, step_size=10000)
    
    # Generate charts
    print("\n📈 Generating Performance Charts...")
    tester.plot_performance_metrics(load_results)
    
    # Save results
    print("\n💾 Saving Results...")
    results_file = tester.save_results()
    
    # Display summary
    print("\n📊 Performance Test Summary")
    print("=" * 50)
    
    report = tester.generate_performance_report()
    summary = report['test_summary']
    
    print(f"Total Tests Run: {summary['total_tests']}")
    print(f"Average Execution Time: {summary['avg_execution_time']:.4f} seconds")
    print(f"Average Throughput: {summary['avg_throughput']:.0f} records/second")
    
    print("\n📈 Complexity Analysis:")
    for complexity, stats in report['complexity_analysis'].items():
        print(f"   {complexity.upper()}: {stats['avg_execution_time']:.4f}s avg, "
              f"{stats['avg_throughput']:.0f} records/s")
    
    print(f"\n🎯 Load Test Results:")
    print(f"   Max Records Tested: {max([r['record_count'] for r in load_results]):,}")
    print(f"   Best Throughput: {max([r['throughput'] for r in load_results]):.0f} records/s")
    print(f"   Peak Memory Usage: {max([r['memory_usage_mb'] for r in load_results]):.1f} MB")
    
    print(f"\n✅ Performance testing completed successfully!")
    print(f"📁 Results saved to: {results_file}")
    print(f"📊 Charts saved to: {tester.output_dir}/")

if __name__ == "__main__":
    main()
