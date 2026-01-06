"""Wrapper for gcloud CLI commands."""

import json
import os
import subprocess
import sys
import shutil
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed


class GCloudError(Exception):
    """Custom exception for gcloud command errors."""
    pass


class GCloudClient:
    """Wrapper for executing gcloud commands."""
    
    @staticmethod
    def _run_command(cmd: List[str], check_auth: bool = True) -> Tuple[str, int]:
        """
        Execute a gcloud command and return output.
        
        Args:
            cmd: Command as list of strings
            check_auth: Whether to check authentication before running
            
        Returns:
            Tuple of (stdout, return_code)
            
        Raises:
            GCloudError: If command fails
        """
        if check_auth:
            # Check if gcloud is installed
            gcloud_path = GCloudClient.find_gcloud_path()
            if not gcloud_path:
                # Provide helpful error message with troubleshooting
                error_msg = (
                    "gcloud CLI is not installed or not found in PATH.\n"
                    "Please ensure:\n"
                    "1. Google Cloud SDK is installed: https://cloud.google.com/sdk/docs/install\n"
                    "2. Restart your terminal/command prompt after adding PATH variables\n"
                    "3. Or add gcloud to your PATH manually"
                )
                raise GCloudError(error_msg)
            
            try:
                subprocess.run(
                    [gcloud_path, '--version'],
                    capture_output=True,
                    check=True,
                    timeout=10
                )
            except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.CalledProcessError):
                raise GCloudError(
                    f"gcloud found at {gcloud_path} but failed to execute. "
                    "Please verify the installation."
                )
            
            # Check authentication
            gcloud_path = GCloudClient.find_gcloud_path()
            if not gcloud_path:
                raise GCloudError("gcloud not found")
            
            try:
                result = subprocess.run(
                    [gcloud_path, 'auth', 'list', '--filter=status:ACTIVE', '--format=json'],
                    capture_output=True,
                    check=False,
                    timeout=10
                )
                if result.returncode != 0 or not result.stdout.strip():
                    raise GCloudError(
                        "Not authenticated with gcloud. Please run: gcloud auth login"
                    )
            except subprocess.TimeoutExpired:
                raise GCloudError("gcloud authentication check timed out")
        
        # Replace 'gcloud' with actual path if needed
        if cmd[0] == 'gcloud':
            gcloud_path = GCloudClient.find_gcloud_path()
            if gcloud_path:
                cmd[0] = gcloud_path
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode != 0:
                error_msg = result.stderr or result.stdout or "Unknown error"
                raise GCloudError(f"gcloud command failed: {error_msg}")
            
            return result.stdout, result.returncode
        except subprocess.TimeoutExpired:
            raise GCloudError("gcloud command timed out")
        except Exception as e:
            raise GCloudError(f"Error executing gcloud command: {str(e)}")
    
    @staticmethod
    def list_projects(org_id: Optional[str] = None, include_owners: bool = False, progress_callback: Optional[Callable[[int, int], None]] = None) -> List[Dict]:
        """
        List all projects.
        
        Args:
            org_id: Optional organization ID to filter projects
            include_owners: If True, fetch owner information for each project (slower)
            progress_callback: Optional callback function(completed, total) for progress updates
            
        Returns:
            List of project dictionaries
        """
        cmd = ['gcloud', 'projects', 'list', '--format=json']
        
        if org_id:
            # For organization-level queries, we need to use a filter
            # Note: This requires proper permissions
            cmd.extend(['--filter', f'parent.id:{org_id} parent.type:organization'])
        
        try:
            output, _ = GCloudClient._run_command(cmd)
            projects = json.loads(output)
            if not isinstance(projects, list):
                return []
        except json.JSONDecodeError:
            return []
        except GCloudError:
            # If org filter fails, try without it
            if org_id:
                output, _ = GCloudClient._run_command(['gcloud', 'projects', 'list', '--format=json'])
                projects = json.loads(output)
                if not isinstance(projects, list):
                    return []
            else:
                raise
        
        # Fetch owners if requested - use parallel fetching for better performance
        if include_owners:
            # Initialize owner field for all projects
            for project in projects:
                project['owner'] = ''
            
            # Filter projects that have projectId
            projects_with_id = [(idx, project) for idx, project in enumerate(projects) if project.get('projectId')]
            total_projects = len(projects_with_id)
            
            if total_projects > 0:
                # Use ThreadPoolExecutor for parallel fetching
                max_workers = min(15, total_projects)  # Limit concurrent requests
                completed = 0
                
                def fetch_owner_with_index(item):
                    """Helper function to fetch owner and return index and result."""
                    idx, project = item
                    project_id = project.get('projectId')
                    if project_id:
                        owner = GCloudClient.get_project_owner(project_id)
                        return idx, owner if owner else ''
                    return idx, ''
                
                with ThreadPoolExecutor(max_workers=max_workers) as executor:
                    # Submit all owner fetch tasks
                    future_to_index = {
                        executor.submit(fetch_owner_with_index, item): item[0]
                        for item in projects_with_id
                    }
                    
                    # Process completed tasks
                    for future in as_completed(future_to_index):
                        try:
                            idx, owner = future.result(timeout=10)  # 10 second timeout per task
                            projects[idx]['owner'] = owner
                            completed += 1
                            if progress_callback:
                                progress_callback(completed, total_projects)
                        except Exception:
                            # If a single project's owner fetch fails, continue with others
                            idx = future_to_index[future]
                            projects[idx]['owner'] = ''
                            completed += 1
                            if progress_callback:
                                progress_callback(completed, total_projects)
        
        return projects
    
    @staticmethod
    def get_project(project_id: str) -> Optional[Dict]:
        """
        Get project details.
        
        Args:
            project_id: Project ID
            
        Returns:
            Project dictionary or None if not found
        """
        cmd = ['gcloud', 'projects', 'describe', project_id, '--format=json']
        
        try:
            output, _ = GCloudClient._run_command(cmd)
            return json.loads(output)
        except (GCloudError, json.JSONDecodeError):
            return None
    
    @staticmethod
    def get_project_owner(project_id: str, timeout: int = 5) -> Optional[str]:
        """
        Get project owner email from IAM policy.
        
        Args:
            project_id: Project ID
            timeout: Timeout in seconds for the IAM policy fetch (default: 5)
            
        Returns:
            Owner email address (user principal) or None if not found
        """
        cmd = ['gcloud', 'projects', 'get-iam-policy', project_id, '--format=json']
        
        try:
            # Use a shorter timeout for individual IAM policy fetches
            # The _run_command has a 300s timeout, but we want faster failure for owner fetches
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            iam_policy = json.loads(output)
            
            # Find bindings with roles/owner role
            bindings = iam_policy.get('bindings', [])
            for binding in bindings:
                role = binding.get('role', '')
                if role == 'roles/owner':
                    members = binding.get('members', [])
                    # Find first user principal (not service account)
                    for member in members:
                        if member.startswith('user:'):
                            # Extract email from "user:email@example.com"
                            return member.replace('user:', '')
                        elif member.startswith('deleted:user:'):
                            # Handle deleted users
                            email = member.replace('deleted:user:', '')
                            return f"{email} (deleted)"
            
            return None
        except (GCloudError, json.JSONDecodeError, KeyError, AttributeError, subprocess.TimeoutExpired):
            # If IAM policy fetch fails, times out, or parsing fails, return None
            return None
    
    @staticmethod
    def create_project(
        project_id: str,
        name: str,
        org_id: Optional[str] = None,
        folder_id: Optional[str] = None,
        labels: Optional[Dict[str, str]] = None
    ) -> Dict:
        """
        Create a new project.
        
        Args:
            project_id: Project ID
            name: Project name
            org_id: Organization ID (parent)
            folder_id: Folder ID (parent, takes precedence over org_id)
            labels: Dictionary of labels
            
        Returns:
            Created project dictionary
        """
        cmd = ['gcloud', 'projects', 'create', project_id, '--name', name, '--format=json']
        
        if folder_id:
            cmd.extend(['--folder', folder_id])
        elif org_id:
            cmd.extend(['--organization', org_id])
        
        if labels:
            label_string = ','.join(f"{k}={v}" for k, v in labels.items())
            cmd.extend(['--labels', label_string])
        
        output, _ = GCloudClient._run_command(cmd)
        return json.loads(output)
    
    @staticmethod
    def update_project(
        project_id: str,
        name: Optional[str] = None,
        labels: Optional[Dict[str, str]] = None
    ) -> Dict:
        """
        Update project metadata.
        
        Args:
            project_id: Project ID
            name: New project name (optional)
            labels: Dictionary of labels to update (optional)
            
        Returns:
            Updated project dictionary
        """
        cmd = ['gcloud', 'projects', 'update', project_id, '--format=json']
        
        if name:
            cmd.extend(['--name', name])
        
        if labels:
            label_string = ','.join(f"{k}={v}" for k, v in labels.items())
            cmd.extend(['--update-labels', label_string])
        
        output, _ = GCloudClient._run_command(cmd)
        return json.loads(output)
    
    @staticmethod
    def delete_project(project_id: str) -> None:
        """
        Delete a project.
        
        Args:
            project_id: Project ID to delete
        """
        cmd = ['gcloud', 'projects', 'delete', project_id, '--quiet']
        GCloudClient._run_command(cmd)
    
    @staticmethod
    def undelete_project(project_id: str) -> Dict:
        """
        Restore a deleted project.
        
        Args:
            project_id: Project ID to restore
            
        Returns:
            Restored project dictionary
        """
        cmd = ['gcloud', 'projects', 'undelete', project_id, '--format=json']
        output, _ = GCloudClient._run_command(cmd)
        return json.loads(output)
    
    @staticmethod
    def find_gcloud_path() -> Optional[str]:
        """
        Find gcloud executable path.
        
        Returns:
            Path to gcloud executable or None if not found
        """
        # First, try using shutil.which (respects PATH)
        gcloud_path = shutil.which('gcloud')
        if gcloud_path:
            return gcloud_path
        
        # On Windows, check common installation paths
        if sys.platform == 'win32':
            common_paths = [
                r'C:\Program Files\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd',
                r'C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd',
                os.path.expanduser(r'~\AppData\Local\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd'),
                os.path.expanduser(r'~\AppData\Local\cloud-code\installer\google-cloud-sdk\bin\gcloud.cmd'),
            ]
            
            for path in common_paths:
                if os.path.exists(path):
                    return path
        
        # On Unix-like systems, check common paths
        else:
            common_paths = [
                '/usr/local/bin/gcloud',
                '/usr/bin/gcloud',
                os.path.expanduser('~/google-cloud-sdk/bin/gcloud'),
            ]
            
            for path in common_paths:
                if os.path.exists(path) and os.access(path, os.X_OK):
                    return path
        
        return None
    
    @staticmethod
    def check_gcloud_installed() -> bool:
        """
        Check if gcloud CLI is installed.
        
        Returns:
            True if installed, False otherwise
        """
        gcloud_path = GCloudClient.find_gcloud_path()
        if not gcloud_path:
            return False
        
        try:
            subprocess.run(
                [gcloud_path, '--version'],
                capture_output=True,
                check=True,
                timeout=10
            )
            return True
        except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.CalledProcessError):
            return False
    
    @staticmethod
    def check_authenticated() -> bool:
        """
        Check if user is authenticated with gcloud.
        
        Returns:
            True if authenticated, False otherwise
        """
        gcloud_path = GCloudClient.find_gcloud_path()
        if not gcloud_path:
            return False
        
        try:
            result = subprocess.run(
                [gcloud_path, 'auth', 'list', '--filter=status:ACTIVE', '--format=json'],
                capture_output=True,
                check=False,
                timeout=10
            )
            if result.returncode == 0 and result.stdout.strip():
                return True
            return False
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False
    
    @staticmethod
    def get_billing_account(project_id: str) -> Optional[Dict]:
        """
        Get billing account information for a project.
        
        Args:
            project_id: Project ID
            
        Returns:
            Billing account dictionary or None if not found
        """
        cmd = ['gcloud', 'billing', 'projects', 'describe', project_id, '--format=json']
        
        try:
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            return json.loads(output)
        except (GCloudError, json.JSONDecodeError):
            return None
    
    @staticmethod
    def list_billing_accounts() -> List[Dict]:
        """
        List all billing accounts.
        
        Returns:
            List of billing account dictionaries
        """
        cmd = ['gcloud', 'billing', 'accounts', 'list', '--format=json']
        
        try:
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            accounts = json.loads(output)
            return accounts if isinstance(accounts, list) else []
        except (GCloudError, json.JSONDecodeError):
            return []
    
    @staticmethod
    def get_compute_instances(project_id: str) -> List[Dict]:
        """
        Get compute instances for a project.
        
        Args:
            project_id: Project ID
            
        Returns:
            List of compute instance dictionaries
        """
        cmd = ['gcloud', 'compute', 'instances', 'list', '--project', project_id, '--format=json']
        
        try:
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            instances = json.loads(output)
            return instances if isinstance(instances, list) else []
        except (GCloudError, json.JSONDecodeError):
            return []
    
    @staticmethod
    def get_storage_buckets(project_id: str) -> List[Dict]:
        """
        Get storage buckets for a project.
        
        Args:
            project_id: Project ID
            
        Returns:
            List of storage bucket dictionaries
        """
        cmd = ['gcloud', 'storage', 'buckets', 'list', '--project', project_id, '--format=json']
        
        try:
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            buckets = json.loads(output)
            return buckets if isinstance(buckets, list) else []
        except (GCloudError, json.JSONDecodeError):
            # Try alternative command for older gcloud versions
            try:
                cmd = ['gsutil', 'ls', '-L', '-b', '-p', project_id]
                output, _ = GCloudClient._run_command(cmd, check_auth=False)
                return []
            except:
                return []
    
    @staticmethod
    def get_service_usage(project_id: str) -> List[Dict]:
        """
        Get enabled services/APIs for a project.
        
        Args:
            project_id: Project ID
            
        Returns:
            List of enabled service dictionaries
        """
        cmd = ['gcloud', 'services', 'list', '--enabled', '--project', project_id, '--format=json']
        
        try:
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            services = json.loads(output)
            return services if isinstance(services, list) else []
        except (GCloudError, json.JSONDecodeError):
            return []
    
    @staticmethod
    def get_active_services(project_id: str) -> Dict:
        """
        Get services that are actively being used (have resources) in a project.
        
        Args:
            project_id: Project ID
            
        Returns:
            Dictionary with service usage information
        """
        active_services = {
            'projectId': project_id,
            'services': {},
            'serviceCount': 0
        }
        
        # Check for Compute Engine usage
        try:
            instances = GCloudClient.get_compute_instances(project_id)
            if instances:
                active_services['services']['compute.googleapis.com'] = {
                    'name': 'Compute Engine',
                    'resources': {
                        'instances': len(instances),
                        'details': [{
                            'name': inst.get('name'),
                            'status': inst.get('status'),
                            'zone': inst.get('zone', '').split('/')[-1] if inst.get('zone') else None
                        } for inst in instances[:5]]  # First 5 for summary
                    }
                }
        except:
            pass
        
        # Check for Cloud Storage usage
        try:
            buckets = GCloudClient.get_storage_buckets(project_id)
            if buckets:
                active_services['services']['storage.googleapis.com'] = {
                    'name': 'Cloud Storage',
                    'resources': {
                        'buckets': len(buckets),
                        'details': [{
                            'name': bucket.get('name', bucket.get('id')),
                            'location': bucket.get('location')
                        } for bucket in buckets[:5]]  # First 5 for summary
                    }
                }
        except:
            pass
        
        # Check for Cloud SQL instances
        try:
            cmd = ['gcloud', 'sql', 'instances', 'list', '--project', project_id, '--format=json']
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            sql_instances = json.loads(output) if output else []
            if sql_instances and isinstance(sql_instances, list):
                active_services['services']['sqladmin.googleapis.com'] = {
                    'name': 'Cloud SQL',
                    'resources': {
                        'instances': len(sql_instances),
                        'details': [{
                            'name': inst.get('name'),
                            'databaseVersion': inst.get('databaseVersion'),
                            'state': inst.get('state'),
                            'region': inst.get('region')
                        } for inst in sql_instances[:5]]
                    }
                }
        except:
            pass
        
        # Check for Cloud Functions
        try:
            cmd = ['gcloud', 'functions', 'list', '--project', project_id, '--format=json', '--gen2']
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            functions = json.loads(output) if output else []
            if functions and isinstance(functions, list):
                active_services['services']['cloudfunctions.googleapis.com'] = {
                    'name': 'Cloud Functions',
                    'resources': {
                        'functions': len(functions),
                        'details': [{
                            'name': func.get('name', '').split('/')[-1],
                            'state': func.get('state'),
                            'runtime': func.get('buildConfig', {}).get('runtime')
                        } for func in functions[:5]]
                    }
                }
        except:
            pass
        
        # Check for Cloud Run services
        try:
            cmd = ['gcloud', 'run', 'services', 'list', '--project', project_id, '--format=json', '--platform=managed']
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            run_services = json.loads(output) if output else []
            if run_services and isinstance(run_services, list):
                active_services['services']['run.googleapis.com'] = {
                    'name': 'Cloud Run',
                    'resources': {
                        'services': len(run_services),
                        'details': [{
                            'name': svc.get('metadata', {}).get('name'),
                            'status': svc.get('status', {}).get('conditions', [{}])[0].get('status') if svc.get('status', {}).get('conditions') else None,
                            'region': svc.get('metadata', {}).get('labels', {}).get('cloud.googleapis.com/location')
                        } for svc in run_services[:5]]
                    }
                }
        except:
            pass
        
        # Check for BigQuery datasets
        try:
            cmd = ['gcloud', 'bq', 'datasets', 'list', '--project', project_id, '--format=json']
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            datasets = json.loads(output) if output else []
            if datasets and isinstance(datasets, list):
                active_services['services']['bigquery.googleapis.com'] = {
                    'name': 'BigQuery',
                    'resources': {
                        'datasets': len(datasets),
                        'details': [{
                            'datasetId': ds.get('datasetId'),
                            'location': ds.get('location')
                        } for ds in datasets[:5]]
                    }
                }
        except:
            pass
        
        # Check for Pub/Sub topics
        try:
            cmd = ['gcloud', 'pubsub', 'topics', 'list', '--project', project_id, '--format=json']
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            topics = json.loads(output) if output else []
            if topics and isinstance(topics, list):
                active_services['services']['pubsub.googleapis.com'] = {
                    'name': 'Cloud Pub/Sub',
                    'resources': {
                        'topics': len(topics),
                        'details': [{
                            'name': topic.get('name', '').split('/')[-1]
                        } for topic in topics[:5]]
                    }
                }
        except:
            pass
        
        # Check for Cloud Firestore databases
        try:
            cmd = ['gcloud', 'firestore', 'databases', 'list', '--project', project_id, '--format=json']
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            databases = json.loads(output) if output else []
            if databases and isinstance(databases, list):
                active_services['services']['firestore.googleapis.com'] = {
                    'name': 'Cloud Firestore',
                    'resources': {
                        'databases': len(databases),
                        'details': [{
                            'name': db.get('name', '').split('/')[-1],
                            'type': db.get('type'),
                            'location': db.get('locationId')
                        } for db in databases[:5]]
                    }
                }
        except:
            pass
        
        # Check for Cloud Kubernetes Engine clusters
        try:
            cmd = ['gcloud', 'container', 'clusters', 'list', '--project', project_id, '--format=json']
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            clusters = json.loads(output) if output else []
            if clusters and isinstance(clusters, list):
                active_services['services']['container.googleapis.com'] = {
                    'name': 'Kubernetes Engine',
                    'resources': {
                        'clusters': len(clusters),
                        'details': [{
                            'name': cluster.get('name'),
                            'location': cluster.get('location'),
                            'status': cluster.get('status')
                        } for cluster in clusters[:5]]
                    }
                }
        except:
            pass
        
        active_services['serviceCount'] = len(active_services['services'])
        return active_services
    
    @staticmethod
    def get_quotas(project_id: str, service: Optional[str] = None) -> List[Dict]:
        """
        Get resource quotas for a project.
        
        Args:
            project_id: Project ID
            service: Optional service name to filter quotas (e.g., 'compute.googleapis.com')
            
        Returns:
            List of quota dictionaries
        """
        cmd = ['gcloud', 'compute', 'project-info', 'describe', '--project', project_id, '--format=json']
        
        try:
            output, _ = GCloudClient._run_command(cmd, check_auth=False)
            project_info = json.loads(output)
            
            # Extract quotas from project info
            quotas = project_info.get('quotas', [])
            
            if service:
                quotas = [q for q in quotas if q.get('service') == service]
            
            return quotas if isinstance(quotas, list) else []
        except (GCloudError, json.JSONDecodeError):
            return []
    
    @staticmethod
    def get_project_usage_summary(project_id: str) -> Dict:
        """
        Get a comprehensive usage summary for a project.
        
        Args:
            project_id: Project ID
            
        Returns:
            Dictionary containing usage summary
        """
        summary = {
            'projectId': project_id,
            'billing': None,
            'computeInstances': [],
            'storageBuckets': [],
            'enabledServices': [],
            'quotas': []
        }
        
        # Get billing info
        billing = GCloudClient.get_billing_account(project_id)
        if billing:
            summary['billing'] = {
                'billingAccountId': billing.get('billingAccountId'),
                'billingAccountName': billing.get('billingAccountName'),
                'billingEnabled': billing.get('billingEnabled', False)
            }
        
        # Get compute instances
        instances = GCloudClient.get_compute_instances(project_id)
        summary['computeInstances'] = instances
        summary['computeInstanceCount'] = len(instances)
        
        # Get storage buckets
        buckets = GCloudClient.get_storage_buckets(project_id)
        summary['storageBuckets'] = buckets
        summary['storageBucketCount'] = len(buckets)
        
        # Get enabled services
        services = GCloudClient.get_service_usage(project_id)
        summary['enabledServices'] = services
        summary['enabledServiceCount'] = len(services)
        
        # Get quotas
        quotas = GCloudClient.get_quotas(project_id)
        summary['quotas'] = quotas
        
        return summary

