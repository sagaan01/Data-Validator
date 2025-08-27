#!/usr/bin/env python3
"""
Master Script to Run All ETL Testing Solutions
Executes all 7 solutions to demonstrate comprehensive ETL testing capabilities
"""

import os
import sys
import time
import subprocess
from datetime import datetime
from pathlib import Path

def print_header(title: str):
    """Print a formatted header"""
    print("\n" + "="*80)
    print(f"🚀 {title}")
    print("="*80)

def print_section(title: str):
    """Print a formatted section"""
    print(f"\n📋 {title}")
    print("-" * 60)

def run_solution(solution_name: str, script_path: str) -> bool:
    """Run a specific ETL testing solution"""
    print_section(f"Running {solution_name}")
    
    try:
        # Change to solution directory
        solution_dir = Path(script_path).parent
        os.chdir(solution_dir)
        
        print(f"📁 Working directory: {os.getcwd()}")
        print(f"🔧 Executing: {os.path.basename(script_path)}")
        
        # Run the solution
        start_time = time.time()
        result = subprocess.run([sys.executable, os.path.basename(script_path)], 
                              capture_output=True, text=True, timeout=300)
        execution_time = time.time() - start_time
        
        # Return to original directory
        os.chdir(Path.cwd().parent)
        
        if result.returncode == 0:
            print(f"✅ {solution_name} completed successfully in {execution_time:.2f}s")
            return True
        else:
            print(f"❌ {solution_name} failed with return code {result.returncode}")
            if result.stderr:
                print(f"Error: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"⏰ {solution_name} timed out after 5 minutes")
        return False
    except Exception as e:
        print(f"💥 {solution_name} failed with exception: {e}")
        return False

def check_dependencies():
    """Check if all required dependencies are available"""
    print_header("Checking Dependencies")
    
    solutions = [
        ("Data Quality Validation", "data_quality_validation/data_quality_validator.py"),
        ("Performance Testing", "performance_testing/etl_performance_tester.py"),
        ("Test Data Management", "test_data_management/test_data_manager.py"),
        ("Schema Evolution Testing", "schema_evolution_testing/schema_evolution_tester.py"),
        ("Integration Testing", "integration_testing/integration_test_framework.py"),
        ("Monitoring & Observability", "monitoring_observability/etl_monitoring_system.py"),
        ("CI/CD Integration", "cicd_integration/etl_cicd_pipeline.py")
    ]
    
    missing_solutions = []
    for name, path in solutions:
        if not Path(path).exists():
            missing_solutions.append(name)
            print(f"❌ {name}: {path} not found")
        else:
            print(f"✅ {name}: {path} found")
    
    if missing_solutions:
        print(f"\n⚠️  Missing solutions: {', '.join(missing_solutions)}")
        return False
    
    return True

def run_all_solutions():
    """Run all ETL testing solutions"""
    print_header("ETL Testing Solutions - Complete Framework Execution")
    
    # Check dependencies first
    if not check_dependencies():
        print("\n❌ Cannot proceed - missing solution files")
        return
    
    # Define all solutions
    solutions = [
        ("Data Quality Validation", "data_quality_validation/data_quality_validator.py"),
        ("Performance Testing", "performance_testing/etl_performance_tester.py"),
        ("Test Data Management", "test_data_management/test_data_manager.py"),
        ("Schema Evolution Testing", "schema_evolution_testing/schema_evolution_tester.py"),
        ("Integration Testing", "integration_testing/integration_test_framework.py"),
        ("Monitoring & Observability", "monitoring_observability/etl_monitoring_system.py"),
        ("CI/CD Integration", "cicd_integration/etl_cicd_pipeline.py")
    ]
    
    # Track results
    results = []
    start_time = time.time()
    
    print_section("Starting Solution Execution")
    print(f"🕐 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Run each solution
    for i, (name, script_path) in enumerate(solutions, 1):
        print(f"\n[{i}/{len(solutions)}] Executing {name}...")
        
        success = run_solution(name, script_path)
        results.append((name, success))
        
        # Small delay between solutions
        if i < len(solutions):
            print("⏳ Waiting 3 seconds before next solution...")
            time.sleep(3)
    
    # Generate summary
    total_time = time.time() - start_time
    successful = sum(1 for _, success in results if success)
    failed = len(results) - successful
    
    print_header("Execution Summary")
    print(f"🕐 Total execution time: {total_time:.2f} seconds")
    print(f"✅ Successful: {successful}")
    print(f"❌ Failed: {failed}")
    print(f"📊 Success rate: {(successful/len(results)*100):.1f}%")
    
    print_section("Detailed Results")
    for name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {name}")
    
    # Check for generated files
    print_section("Generated Output Files")
    output_files = [
        "validation_results.json",
        "performance_test_results.json",
        "test_data_output/",
        "schema_evolution_results.json",
        "integration_test_results.json",
        "monitoring_data.json",
        "pipeline_results.json"
    ]
    
    for file_path in output_files:
        if Path(file_path).exists():
            print(f"📄 {file_path}")
        else:
            print(f"❌ {file_path} (not found)")
    
    # Final status
    if failed == 0:
        print_header("🎉 All Solutions Executed Successfully!")
        print("Your ETL testing framework is ready to use!")
    else:
        print_header("⚠️  Some Solutions Failed")
        print("Check the output above for details on failed solutions.")
        print("You may need to install additional dependencies or fix configuration issues.")

def main():
    """Main execution function"""
    try:
        run_all_solutions()
    except KeyboardInterrupt:
        print("\n\n⏹️  Execution interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
