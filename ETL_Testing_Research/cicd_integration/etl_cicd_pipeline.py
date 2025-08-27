#!/usr/bin/env python3
"""
ETL CI/CD Integration Framework
Handles the seventh most common ETL testing pain point: CI/CD Integration
"""

import json
import yaml
import os
import subprocess
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
import logging
import git
import docker
import requests
from pathlib import Path
import tempfile
import shutil

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GitManager:
    """Manages Git operations for CI/CD"""
    
    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path)
        self.repo = git.Repo(repo_path)
        
    def get_current_branch(self) -> str:
        """Get current branch name"""
        return self.repo.active_branch.name
    
    def get_latest_commit(self) -> str:
        """Get latest commit hash"""
        return self.repo.head.commit.hexsha
    
    def get_changed_files(self, base_branch: str = "main") -> List[str]:
        """Get list of changed files compared to base branch"""
        try:
            base_commit = self.repo.commit(base_branch)
            current_commit = self.repo.head.commit
            
            diff = base_commit.diff(current_commit)
            changed_files = []
            
            for change in diff:
                if change.a_path:
                    changed_files.append(change.a_path)
                if change.b_path:
                    changed_files.append(change.b_path)
            
            return list(set(changed_files))
        except Exception as e:
            logger.error(f"Error getting changed files: {e}")
            return []
    
    def create_feature_branch(self, branch_name: str) -> bool:
        """Create a new feature branch"""
        try:
            new_branch = self.repo.create_head(branch_name)
            new_branch.checkout()
            logger.info(f"Created and switched to branch: {branch_name}")
            return True
        except Exception as e:
            logger.error(f"Error creating branch {branch_name}: {e}")
            return False
    
    def commit_changes(self, message: str, files: Optional[List[str]] = None) -> bool:
        """Commit changes to git"""
        try:
            if files:
                self.repo.index.add(files)
            else:
                self.repo.index.add("*")
            
            self.repo.index.commit(message)
            logger.info(f"Committed changes: {message}")
            return True
        except Exception as e:
            logger.error(f"Error committing changes: {e}")
            return False
    
    def push_changes(self, remote: str = "origin") -> bool:
        """Push changes to remote"""
        try:
            self.repo.remote(remote).push()
            logger.info(f"Pushed changes to {remote}")
            return True
        except Exception as e:
            logger.error(f"Error pushing changes: {e}")
            return False

class TestRunner:
    """Runs ETL tests in CI/CD environment"""
    
    def __init__(self, test_dir: str = "tests"):
        self.test_dir = Path(test_dir)
        self.test_results = []
        self.coverage_data = {}
        
    def run_unit_tests(self, test_pattern: str = "test_*.py") -> Dict[str, Any]:
        """Run unit tests"""
        logger.info("Running unit tests...")
        
        start_time = time.time()
        
        try:
            # Run pytest with coverage
            cmd = [
                "python", "-m", "pytest",
                str(self.test_dir),
                "-k", test_pattern,
                "--cov=.",
                "--cov-report=html",
                "--cov-report=json",
                "--cov-report=term-missing",
                "-v"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, cwd=os.getcwd())
            
            test_duration = time.time() - start_time
            
            # Parse test results
            test_result = {
                "type": "unit_tests",
                "pattern": test_pattern,
                "duration": round(test_duration, 2),
                "return_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "success": result.returncode == 0,
                "timestamp": datetime.now().isoformat()
            }
            
            # Parse coverage if available
            coverage_file = Path("htmlcov/coverage.json")
            if coverage_file.exists():
                try:
                    with open(coverage_file, 'r') as f:
                        self.coverage_data = json.load(f)
                        test_result["coverage"] = self.coverage_data
                except Exception as e:
                    logger.warning(f"Could not parse coverage data: {e}")
            
            self.test_results.append(test_result)
            return test_result
            
        except Exception as e:
            logger.error(f"Error running unit tests: {e}")
            return {
                "type": "unit_tests",
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def run_integration_tests(self, test_pattern: str = "test_integration_*.py") -> Dict[str, Any]:
        """Run integration tests"""
        logger.info("Running integration tests...")
        
        start_time = time.time()
        
        try:
            cmd = [
                "python", "-m", "pytest",
                str(self.test_dir),
                "-k", test_pattern,
                "--integration",
                "-v",
                "--tb=short"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, cwd=os.getcwd())
            
            test_duration = time.time() - start_time
            
            test_result = {
                "type": "integration_tests",
                "pattern": test_pattern,
                "duration": round(test_duration, 2),
                "return_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "success": result.returncode == 0,
                "timestamp": datetime.now().isoformat()
            }
            
            self.test_results.append(test_result)
            return test_result
            
        except Exception as e:
            logger.error(f"Error running integration tests: {e}")
            return {
                "type": "integration_tests",
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def run_performance_tests(self, test_pattern: str = "test_performance_*.py") -> Dict[str, Any]:
        """Run performance tests"""
        logger.info("Running performance tests...")
        
        start_time = time.time()
        
        try:
            cmd = [
                "python", "-m", "pytest",
                str(self.test_dir),
                "-k", test_pattern,
                "--benchmark-only",
                "-v"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, cwd=os.getcwd())
            
            test_duration = time.time() - start_time
            
            test_result = {
                "type": "performance_tests",
                "pattern": test_pattern,
                "duration": round(test_duration, 2),
                "return_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "success": result.returncode == 0,
                "timestamp": datetime.now().isoformat()
            }
            
            self.test_results.append(test_result)
            return test_result
            
        except Exception as e:
            logger.error(f"Error running performance tests: {e}")
            return {
                "type": "performance_tests",
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def run_all_tests(self) -> Dict[str, Any]:
        """Run all test types"""
        logger.info("Running all tests...")
        
        overall_start = time.time()
        
        # Run different test types
        unit_result = self.run_unit_tests()
        integration_result = self.run_integration_tests()
        performance_result = self.run_performance_tests()
        
        overall_duration = time.time() - overall_start
        
        # Calculate overall success
        all_success = all([
            unit_result.get("success", False),
            integration_result.get("success", False),
            performance_result.get("success", False)
        ])
        
        overall_result = {
            "type": "all_tests",
            "duration": round(overall_duration, 2),
            "success": all_success,
            "test_results": {
                "unit": unit_result,
                "integration": integration_result,
                "performance": performance_result
            },
            "timestamp": datetime.now().isoformat()
        }
        
        self.test_results.append(overall_result)
        return overall_result

class DockerManager:
    """Manages Docker operations for CI/CD"""
    
    def __init__(self):
        try:
            self.client = docker.from_env()
            self.available = True
        except Exception as e:
            logger.warning(f"Docker not available: {e}")
            self.available = False
    
    def build_image(self, dockerfile_path: str, tag: str, context: str = ".") -> Optional[str]:
        """Build Docker image"""
        if not self.available:
            logger.warning("Docker not available, skipping build")
            return None
        
        try:
            logger.info(f"Building Docker image: {tag}")
            
            image, logs = self.client.images.build(
                path=context,
                dockerfile=dockerfile_path,
                tag=tag,
                rm=True
            )
            
            logger.info(f"Successfully built image: {image.id}")
            return image.id
            
        except Exception as e:
            logger.error(f"Error building Docker image: {e}")
            return None
    
    def run_container(self, image_name: str, command: str = None, environment: Dict[str, str] = None) -> Dict[str, Any]:
        """Run Docker container"""
        if not self.available:
            logger.warning("Docker not available, skipping container run")
            return {"success": False, "error": "Docker not available"}
        
        try:
            logger.info(f"Running container from image: {image_name}")
            
            container = self.client.containers.run(
                image_name,
                command=command,
                environment=environment,
                detach=True,
                remove=True
            )
            
            # Wait for container to finish
            result = container.wait()
            
            # Get logs
            logs = container.logs().decode('utf-8')
            
            container.remove()
            
            return {
                "success": result["StatusCode"] == 0,
                "exit_code": result["StatusCode"],
                "logs": logs,
                "container_id": container.id
            }
            
        except Exception as e:
            logger.error(f"Error running Docker container: {e}")
            return {"success": False, "error": str(e)}

class DeploymentManager:
    """Manages deployment operations"""
    
    def __init__(self):
        self.deployment_history = []
    
    def deploy_to_staging(self, build_artifact: str) -> Dict[str, Any]:
        """Deploy to staging environment"""
        logger.info(f"Deploying to staging: {build_artifact}")
        
        # Simulate deployment process
        deployment_start = time.time()
        time.sleep(2)  # Simulate deployment time
        
        deployment_result = {
            "environment": "staging",
            "build_artifact": build_artifact,
            "status": "success",
            "deployment_time": round(time.time() - deployment_start, 2),
            "timestamp": datetime.now().isoformat()
        }
        
        self.deployment_history.append(deployment_result)
        return deployment_result
    
    def deploy_to_production(self, build_artifact: str) -> Dict[str, Any]:
        """Deploy to production environment"""
        logger.info(f"Deploying to production: {build_artifact}")
        
        # Simulate deployment process
        deployment_start = time.time()
        time.sleep(3)  # Simulate deployment time
        
        deployment_result = {
            "environment": "production",
            "build_artifact": build_artifact,
            "status": "success",
            "deployment_time": round(time.time() - deployment_start, 2),
            "timestamp": datetime.now().isoformat()
        }
        
        self.deployment_history.append(deployment_result)
        return deployment_result
    
    def rollback_deployment(self, environment: str, previous_build: str) -> Dict[str, Any]:
        """Rollback deployment to previous version"""
        logger.info(f"Rolling back {environment} to {previous_build}")
        
        rollback_start = time.time()
        time.sleep(2)  # Simulate rollback time
        
        rollback_result = {
            "environment": environment,
            "action": "rollback",
            "target_build": previous_build,
            "status": "success",
            "rollback_time": round(time.time() - rollback_start, 2),
            "timestamp": datetime.now().isoformat()
        }
        
        self.deployment_history.append(rollback_result)
        return rollback_result

class ETLPipeline:
    """Main ETL CI/CD Pipeline"""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.git_manager = GitManager(project_root)
        self.test_runner = TestRunner()
        self.docker_manager = DockerManager()
        self.deployment_manager = DeploymentManager()
        self.pipeline_results = []
        
    def run_pipeline(self, pipeline_type: str = "full") -> Dict[str, Any]:
        """Run the complete CI/CD pipeline"""
        logger.info(f"Starting {pipeline_type} pipeline...")
        
        pipeline_start = time.time()
        pipeline_steps = []
        
        try:
            # Step 1: Code Analysis
            logger.info("Step 1: Code Analysis")
            code_analysis = self._analyze_code()
            pipeline_steps.append(("code_analysis", code_analysis))
            
            if not code_analysis["success"]:
                return self._create_pipeline_result("failed", pipeline_steps, pipeline_start)
            
            # Step 2: Testing
            logger.info("Step 2: Testing")
            if pipeline_type in ["full", "test"]:
                test_result = self.test_runner.run_all_tests()
                pipeline_steps.append(("testing", test_result))
                
                if not test_result["success"]:
                    return self._create_pipeline_result("failed", pipeline_steps, pipeline_start)
            
            # Step 3: Build
            logger.info("Step 3: Build")
            if pipeline_type in ["full", "build"]:
                build_result = self._build_application()
                pipeline_steps.append(("build", build_result))
                
                if not build_result["success"]:
                    return self._create_pipeline_result("failed", pipeline_steps, pipeline_start)
            
            # Step 4: Deploy to Staging
            logger.info("Step 4: Deploy to Staging")
            if pipeline_type in ["full", "deploy"]:
                staging_deployment = self.deployment_manager.deploy_to_staging(
                    build_result.get("build_id", "unknown")
                )
                pipeline_steps.append(("staging_deployment", staging_deployment))
                
                if staging_deployment["status"] != "success":
                    return self._create_pipeline_result("failed", pipeline_steps, pipeline_start)
            
            # Step 5: Production Deployment (if auto-deploy enabled)
            if pipeline_type == "full" and os.getenv("AUTO_DEPLOY_PRODUCTION", "false").lower() == "true":
                logger.info("Step 5: Deploy to Production")
                production_deployment = self.deployment_manager.deploy_to_production(
                    build_result.get("build_id", "unknown")
                )
                pipeline_steps.append(("production_deployment", production_deployment))
            
            # Pipeline successful
            return self._create_pipeline_result("success", pipeline_steps, pipeline_start)
            
        except Exception as e:
            logger.error(f"Pipeline failed with error: {e}")
            pipeline_steps.append(("error", {"error": str(e)}))
            return self._create_pipeline_result("failed", pipeline_steps, pipeline_start)
    
    def _analyze_code(self) -> Dict[str, Any]:
        """Analyze code quality and security"""
        logger.info("Analyzing code...")
        
        analysis_start = time.time()
        
        try:
            # Check for common issues
            issues = []
            
            # Check for hardcoded secrets
            secret_patterns = ["password", "secret", "key", "token", "api_key"]
            for pattern in secret_patterns:
                cmd = f"grep -r -i '{pattern}' {self.project_root} --include='*.py' --include='*.yml' --include='*.yaml' --include='*.env'"
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                if result.stdout:
                    issues.append(f"Potential hardcoded {pattern} found")
            
            # Check code complexity
            try:
                cmd = ["radon", "cc", str(self.project_root), "-a"]
                result = subprocess.run(cmd, capture_output=True, text=True)
                if result.returncode == 0:
                    complexity_score = len([line for line in result.stdout.split('\n') if 'A' in line or 'B' in line or 'C' in line])
                    if complexity_score > 10:
                        issues.append(f"High code complexity: {complexity_score} complex functions")
            except FileNotFoundError:
                logger.warning("Radon not available for complexity analysis")
            
            analysis_duration = time.time() - analysis_start
            
            return {
                "success": len(issues) == 0,
                "issues": issues,
                "duration": round(analysis_duration, 2),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error in code analysis: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def _build_application(self) -> Dict[str, Any]:
        """Build the application"""
        logger.info("Building application...")
        
        build_start = time.time()
        
        try:
            # Check if Dockerfile exists
            dockerfile_path = self.project_root / "Dockerfile"
            if dockerfile_path.exists():
                # Build Docker image
                build_id = self.docker_manager.build_image(
                    "Dockerfile",
                    f"etl-app:{datetime.now().strftime('%Y%m%d-%H%M%S')}",
                    str(self.project_root)
                )
                
                if build_id:
                    return {
                        "success": True,
                        "build_type": "docker",
                        "build_id": build_id,
                        "duration": round(time.time() - build_start, 2),
                        "timestamp": datetime.now().isoformat()
                    }
                else:
                    return {
                        "success": False,
                        "error": "Docker build failed",
                        "timestamp": datetime.now().isoformat()
                    }
            else:
                # Simple Python build
                return {
                    "success": True,
                    "build_type": "python",
                    "build_id": f"python-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
                    "duration": round(time.time() - build_start, 2),
                    "timestamp": datetime.now().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Error building application: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def _create_pipeline_result(self, status: str, steps: List[tuple], start_time: float) -> Dict[str, Any]:
        """Create pipeline result summary"""
        duration = time.time() - start_time
        
        result = {
            "status": status,
            "duration": round(duration, 2),
            "steps": {step_name: step_data for step_name, step_data in steps},
            "timestamp": datetime.now().isoformat(),
            "git_info": {
                "branch": self.git_manager.get_current_branch(),
                "commit": self.git_manager.get_latest_commit(),
                "changed_files": self.git_manager.get_changed_files()
            }
        }
        
        self.pipeline_results.append(result)
        return result
    
    def generate_pipeline_report(self) -> str:
        """Generate pipeline execution report"""
        if not self.pipeline_results:
            return "No pipeline results available"
        
        latest_result = self.pipeline_results[-1]
        
        report = f"""
=== ETL CI/CD PIPELINE REPORT ===
Generated: {datetime.now().isoformat()}

PIPELINE STATUS: {latest_result['status'].upper()}
Duration: {latest_result['duration']}s
Branch: {latest_result['git_info']['branch']}
Commit: {latest_result['git_info']['commit'][:8]}

EXECUTION STEPS:
"""
        
        for step_name, step_data in latest_result['steps'].items():
            if isinstance(step_data, dict):
                if step_data.get('success', True):
                    status = "✅ PASS"
                else:
                    status = "❌ FAIL"
                
                duration = step_data.get('duration', 'N/A')
                report += f"{status} {step_name.replace('_', ' ').title()}"
                
                if duration != 'N/A':
                    report += f" ({duration}s)"
                
                if 'error' in step_data:
                    report += f" - Error: {step_data['error']}"
                
                report += "\n"
        
        # Summary
        total_pipelines = len(self.pipeline_results)
        successful_pipelines = sum(1 for r in self.pipeline_results if r['status'] == 'success')
        success_rate = (successful_pipelines / total_pipelines) * 100 if total_pipelines > 0 else 0
        
        report += f"""
SUMMARY:
Total Pipelines: {total_pipelines}
Successful: {successful_pipelines}
Failed: {total_pipelines - successful_pipelines}
Success Rate: {success_rate:.1f}%
"""
        
        return report
    
    def save_pipeline_results(self, filename: str = "pipeline_results.json"):
        """Save pipeline results to JSON file"""
        with open(filename, 'w') as f:
            json.dump(self.pipeline_results, f, indent=2, default=str)
        
        logger.info(f"Pipeline results saved to {filename}")

def main():
    """Main execution function demonstrating CI/CD pipeline capabilities"""
    print("🚀 Starting ETL CI/CD Integration Demo")
    print("=" * 50)
    
    # Initialize pipeline
    pipeline = ETLPipeline()
    
    # Run full pipeline
    print("🔄 Running full CI/CD pipeline...")
    pipeline_result = pipeline.run_pipeline("full")
    
    # Display results
    print(f"\n📋 Pipeline Status: {pipeline_result['status'].upper()}")
    print(f"Duration: {pipeline_result['duration']}s")
    
    # Show step results
    print("\n📊 Pipeline Steps:")
    for step_name, step_data in pipeline_result['steps'].items():
        if isinstance(step_data, dict):
            status = "✅ PASS" if step_data.get('success', True) else "❌ FAIL"
            duration = step_data.get('duration', 'N/A')
            print(f"  {status} {step_name.replace('_', ' ').title()}")
            
            if duration != 'N/A':
                print(f"    Duration: {duration}s")
            
            if 'error' in step_data:
                print(f"    Error: {step_data['error']}")
    
    # Generate and display report
    print("\n📋 Pipeline Report:")
    report = pipeline.generate_pipeline_report()
    print(report)
    
    # Save results
    pipeline.save_pipeline_results()
    
    print("\n✅ ETL CI/CD Integration Demo Completed!")
    print("Pipeline results saved to pipeline_results.json")

if __name__ == "__main__":
    main()
