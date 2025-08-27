#!/usr/bin/env python3
"""
ETL Performance Testing Framework
Handles the second most common ETL testing pain point: Performance Testing
"""

import time
import psutil
import threading
import statistics
from datetime import datetime
import json
import logging
from typing import Dict, List, Any, Callable
import pandas as pd
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
import matplotlib.pyplot as plt
import seaborn as sns

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ETLPerformanceTester:
    def __init__(self):
        """Initialize the ETL Performance Tester"""
        self.test_results = []
        self.performance_metrics = {}
        self.system_monitoring = {}
        
    def create_sample_etl_data(self, size: int = 10000) -> pd.DataFrame:
        """Create sample data for ETL performance testing"""
        np.random.seed(42)
        
        # Simulate large dataset
        data = {
            'id': range(1, size + 1),
            'timestamp': pd.date_range('2023-01-01', periods=size, freq='S'),
            'value': np.random.normal(100, 25, size),
            'category': np.random.choice(['A', 'B', 'C', 'D'], size),
            'status': np.random.choice(['active', 'inactive'], size),
            'score': np.random.uniform(0, 100, size)
        }
        
        return pd.DataFrame(data)
    
    def simulate_etl_transformation(self, df: pd.DataFrame, complexity: str = "medium") -> pd.DataFrame:
        """Simulate ETL transformation operations"""
        start_time = time.time()
        
        # Simulate different complexity levels
        if complexity == "simple":
            # Basic operations
            df['value_squared'] = df['value'] ** 2
            df['category_upper'] = df['category'].str.upper()
            
        elif complexity == "medium":
            # Medium complexity operations
            df['value_squared'] = df['value'] ** 2
            df['category_upper'] = df['category'].str.upper()
            df['score_normalized'] = (df['score'] - df['score'].mean()) / df['score'].std()
            df['status_binary'] = (df['status'] == 'active').astype(int)
            
        elif complexity == "complex":
            # Complex operations
            df['value_squared'] = df['value'] ** 2
            df['category_upper'] = df['category'].str.upper()
            df['score_normalized'] = (df['score'] - df['score'].mean()) / df['score'].std()
            df['status_binary'] = (df['status'] == 'active').astype(int)
            
            # Add rolling calculations
            df['value_rolling_mean'] = df['value'].rolling(window=5, min_periods=1).mean()
            df['value_rolling_std'] = df['value'].rolling(window=5, min_periods=1).std()
            
            # Add conditional logic
            df['value_category'] = pd.cut(df['value'], bins=5, labels=['Very Low', 'Low', 'Medium', 'High', 'Very High'])
            
        # Simulate processing time
        time.sleep(0.01)  # Simulate actual processing
        
        processing_time = time.time() - start_time
        return df, processing_time
    
    def measure_memory_usage(self) -> Dict[str, float]:
        """Measure current memory usage"""
        process = psutil.Process()
        memory_info = process.memory_info()
        
        return {
            'rss_mb': memory_info.rss / 1024 / 1024,  # Resident Set Size in MB
            'vms_mb': memory_info.vms / 1024 / 1024,  # Virtual Memory Size in MB
            'percent': process.memory_percent()
        }
    
    def measure_cpu_usage(self) -> Dict[str, float]:
        """Measure current CPU usage"""
        return {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'cpu_count': psutil.cpu_count()
        }
    
    def run_performance_test(self, 
                           data_size: int = 10000, 
                           complexity: str = "medium",
                           iterations: int = 5) -> Dict[str, Any]:
        """Run comprehensive performance test"""
        logger.info(f"Starting performance test: {data_size} records, {complexity} complexity, {iterations} iterations")
        
        test_results = []
        memory_usage = []
        cpu_usage = []
        
        for i in range(iterations):
            logger.info(f"Running iteration {i+1}/{iterations}")
            
            # Measure baseline system metrics
            baseline_memory = self.measure_memory_usage()
            baseline_cpu = self.measure_cpu_usage()
            
            # Create test data
            start_time = time.time()
            test_data = self.create_sample_etl_data(data_size)
            data_creation_time = time.time() - start_time
            
            # Run ETL transformation
            start_time = time.time()
            transformed_data, processing_time = self.simulate_etl_transformation(test_data, complexity)
            transformation_time = time.time() - start_time
            
            # Measure final system metrics
            final_memory = self.measure_memory_usage()
            final_cpu = self.measure_cpu_usage()
            
            # Calculate memory delta
            memory_delta = {
                'rss_delta_mb': final_memory['rss_mb'] - baseline_memory['rss_mb'],
                'vms_delta_mb': final_memory['vms_mb'] - baseline_memory['vms_mb']
            }
            
            iteration_result = {
                'iteration': i + 1,
                'data_size': data_size,
                'complexity': complexity,
                'data_creation_time': round(data_creation_time, 4),
                'transformation_time': round(transformation_time, 4),
                'total_time': round(data_creation_time + transformation_time, 4),
                'processing_time': round(processing_time, 4),
                'baseline_memory': baseline_memory,
                'final_memory': final_memory,
                'memory_delta': memory_delta,
                'baseline_cpu': baseline_cpu,
                'final_cpu': final_cpu,
                'records_per_second': round(data_size / (data_creation_time + transformation_time), 2)
            }
            
            test_results.append(iteration_result)
            memory_usage.append(memory_delta)
            cpu_usage.append(final_cpu['cpu_percent'])
            
            # Small delay between iterations
            time.sleep(0.5)
        
        # Calculate aggregate metrics
        total_times = [r['total_time'] for r in test_results]
        processing_times = [r['processing_time'] for r in test_results]
        records_per_second = [r['records_per_second'] for r in test_results]
        
        aggregate_metrics = {
            'test_config': {
                'data_size': data_size,
                'complexity': complexity,
                'iterations': iterations
            },
            'timing': {
                'total_time': {
                    'mean': round(statistics.mean(total_times), 4),
                    'median': round(statistics.median(total_times), 4),
                    'min': round(min(total_times), 4),
                    'max': round(max(total_times), 4),
                    'std': round(statistics.stdev(total_times), 4) if len(total_times) > 1 else 0
                },
                'processing_time': {
                    'mean': round(statistics.mean(processing_times), 4),
                    'median': round(statistics.median(processing_times), 4),
                    'min': round(min(processing_times), 4),
                    'max': round(max(processing_times), 4),
                    'std': round(statistics.stdev(processing_times), 4) if len(processing_times) > 1 else 0
                }
            },
            'throughput': {
                'records_per_second': {
                    'mean': round(statistics.mean(records_per_second), 2),
                    'median': round(statistics.median(records_per_second), 2),
                    'min': round(min(records_per_second), 2),
                    'max': round(max(records_per_second), 2)
                }
            },
            'memory': {
                'rss_delta_mean_mb': round(statistics.mean([m['rss_delta_mb'] for m in memory_usage]), 2),
                'vms_delta_mean_mb': round(statistics.mean([m['vms_delta_mb'] for m in memory_usage]), 2)
            },
            'cpu': {
                'mean_percent': round(statistics.mean(cpu_usage), 2),
                'max_percent': round(max(cpu_usage), 2)
            }
        }
        
        test_summary = {
            'timestamp': datetime.now().isoformat(),
            'aggregate_metrics': aggregate_metrics,
            'detailed_results': test_results
        }
        
        self.test_results.append(test_summary)
        return test_summary
    
    def run_load_test(self, 
                     data_sizes: List[int] = [1000, 5000, 10000, 25000],
                     complexity_levels: List[str] = ["simple", "medium", "complex"]) -> Dict[str, Any]:
        """Run load testing across different data sizes and complexity levels"""
        logger.info("Starting comprehensive load testing...")
        
        load_test_results = {}
        
        for complexity in complexity_levels:
            load_test_results[complexity] = {}
            for size in data_sizes:
                logger.info(f"Testing {size} records with {complexity} complexity")
                result = self.run_performance_test(size, complexity, iterations=3)
                load_test_results[complexity][size] = result
        
        return load_test_results
    
    def generate_performance_report(self, test_summary: Dict[str, Any]) -> str:
        """Generate a human-readable performance report"""
        metrics = test_summary['aggregate_metrics']
        
        report = f"""
=== ETL PERFORMANCE TEST REPORT ===
Generated: {test_summary['timestamp']}

TEST CONFIGURATION:
- Data Size: {metrics['test_config']['data_size']:,} records
- Complexity: {metrics['test_config']['complexity'].title()}
- Iterations: {metrics['test_config']['iterations']}

PERFORMANCE METRICS:
Timing (seconds):
- Total Time: {metrics['timing']['total_time']['mean']}s (mean) ± {metrics['timing']['total_time']['std']}s
- Processing Time: {metrics['timing']['processing_time']['mean']}s (mean) ± {metrics['timing']['processing_time']['std']}s

Throughput:
- Records/Second: {metrics['throughput']['records_per_second']['mean']} records/s

Resource Usage:
- Memory Delta: {metrics['memory']['rss_delta_mean_mb']} MB (RSS)
- CPU Usage: {metrics['cpu']['mean_percent']}% (mean)

PERFORMANCE ANALYSIS:
"""
        
        # Performance analysis
        if metrics['throughput']['records_per_second']['mean'] > 1000:
            report += "✅ EXCELLENT: High throughput achieved\n"
        elif metrics['throughput']['records_per_second']['mean'] > 500:
            report += "✅ GOOD: Acceptable throughput\n"
        elif metrics['throughput']['records_per_second']['mean'] > 100:
            report += "⚠️  MODERATE: Performance could be improved\n"
        else:
            report += "❌ POOR: Performance needs optimization\n"
        
        if metrics['memory']['rss_delta_mean_mb'] < 100:
            report += "✅ EXCELLENT: Low memory usage\n"
        elif metrics['memory']['rss_delta_mean_mb'] < 500:
            report += "✅ GOOD: Reasonable memory usage\n"
        else:
            report += "⚠️  HIGH: Memory usage could be optimized\n"
        
        return report
    
    def save_results(self, filename: str = "performance_test_results.json"):
        """Save test results to JSON file"""
        with open(filename, 'w') as f:
            json.dump(self.test_results, f, indent=2, default=str)
        logger.info(f"Results saved to {filename}")
    
    def plot_performance_metrics(self, save_path: str = "performance_metrics.png"):
        """Generate performance visualization charts"""
        if not self.test_results:
            logger.warning("No test results to plot")
            return
        
        # Extract data for plotting
        complexities = []
        data_sizes = []
        throughputs = []
        memory_usage = []
        
        for result in self.test_results:
            metrics = result['aggregate_metrics']
            complexities.append(metrics['test_config']['complexity'])
            data_sizes.append(metrics['test_config']['data_size'])
            throughputs.append(metrics['throughput']['records_per_second']['mean'])
            memory_usage.append(metrics['memory']['rss_delta_mean_mb'])
        
        # Create subplots
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))
        
        # Throughput vs Data Size
        ax1.scatter(data_sizes, throughputs, c=[hash(c) % 10 for c in complexities], alpha=0.7)
        ax1.set_xlabel('Data Size (records)')
        ax1.set_ylabel('Throughput (records/second)')
        ax1.set_title('Throughput vs Data Size')
        ax1.grid(True, alpha=0.3)
        
        # Memory Usage vs Data Size
        ax2.scatter(data_sizes, memory_usage, c=[hash(c) % 10 for c in complexities], alpha=0.7)
        ax2.set_xlabel('Data Size (records)')
        ax2.set_ylabel('Memory Usage (MB)')
        ax2.set_title('Memory Usage vs Data Size')
        ax2.grid(True, alpha=0.3)
        
        # Performance by Complexity
        complexity_data = {}
        for i, complexity in enumerate(complexities):
            if complexity not in complexity_data:
                complexity_data[complexity] = []
            complexity_data[complexity].append(throughputs[i])
        
        ax3.boxplot(complexity_data.values(), labels=complexity_data.keys())
        ax3.set_ylabel('Throughput (records/second)')
        ax3.set_title('Performance by Complexity Level')
        ax3.grid(True, alpha=0.3)
        
        # Memory by Complexity
        complexity_memory = {}
        for i, complexity in enumerate(complexities):
            if complexity not in complexity_memory:
                complexity_memory[complexity] = []
            complexity_memory[complexity].append(memory_usage[i])
        
        ax4.boxplot(complexity_memory.values(), labels=complexity_memory.keys())
        ax4.set_ylabel('Memory Usage (MB)')
        ax4.set_title('Memory Usage by Complexity Level')
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        logger.info(f"Performance charts saved to {save_path}")

def main():
    """Main execution function"""
    print("🚀 Starting ETL Performance Testing Demo")
    print("=" * 50)
    
    # Initialize tester
    tester = ETLPerformanceTester()
    
    # Run single performance test
    print("📊 Running single performance test...")
    single_test_result = tester.run_performance_test(10000, "medium", 3)
    
    # Generate and display report
    print("\n📋 Performance Report:")
    report = tester.generate_performance_report(single_test_result)
    print(report)
    
    # Run load testing
    print("\n🔥 Running load testing across different scenarios...")
    load_test_results = tester.run_load_test(
        data_sizes=[1000, 5000, 10000],
        complexity_levels=["simple", "medium"]
    )
    
    # Generate visualization
    print("\n📈 Generating performance charts...")
    tester.plot_performance_metrics()
    
    # Save results
    tester.save_results()
    
    print("\n✅ ETL Performance Testing Demo Completed!")
    print("Results saved to performance_test_results.json")
    print("Charts saved to performance_metrics.png")

if __name__ == "__main__":
    main()
