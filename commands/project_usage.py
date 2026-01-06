"""Project usage command."""

import click
import json
from typing import Optional

from utils.gcloud_client import GCloudClient, GCloudError


@click.command(name='usage')
@click.option('--project-id', help='Project ID (if not specified, shows usage for all projects)')
@click.option('--org-id', help='Organization ID to check usage for all projects')
@click.option('--billing', is_flag=True, help='Show billing information only')
@click.option('--compute', is_flag=True, help='Show compute instances only')
@click.option('--storage', is_flag=True, help='Show storage buckets only')
@click.option('--services', is_flag=True, help='Show enabled services/APIs only')
@click.option('--active-services', is_flag=True, help='Show actively used services (with resources) only')
@click.option('--quotas', is_flag=True, help='Show resource quotas only')
@click.option('--summary', is_flag=True, default=True, help='Show usage summary (default)')
@click.option('--format', 'output_format', default='table', type=click.Choice(['table', 'json']),
              help='Output format (default: table)')
def project_usage(project_id, org_id, billing, compute, storage, services, active_services, quotas, summary, output_format):
    """Get project usage statistics and resource information."""
    try:
        # Determine which projects to check
        if project_id:
            projects_to_check = [{'projectId': project_id}]
        elif org_id:
            click.echo("Fetching projects in organization...", err=True)
            projects = GCloudClient.list_projects(org_id=org_id)
            projects_to_check = projects
        else:
            click.echo("Error: --project-id or --org-id is required", err=True)
            exit(1)
        
        if not projects_to_check:
            click.echo("No projects found.")
            return
        
        # Collect usage data
        usage_data = []
        
        for project in projects_to_check:
            pid = project.get('projectId') or project.get('project_id')
            if not pid:
                continue
            
            click.echo(f"Gathering usage data for {pid}...", err=True)
            
            project_usage_info = {
                'projectId': pid,
                'projectName': project.get('name', 'N/A')
            }
            
            # Get billing info
            if billing or summary:
                billing_info = GCloudClient.get_billing_account(pid)
                if billing_info:
                    project_usage_info['billing'] = {
                        'billingAccountId': billing_info.get('billingAccountId', 'N/A'),
                        'billingAccountName': billing_info.get('billingAccountName', 'N/A'),
                        'billingEnabled': billing_info.get('billingEnabled', False)
                    }
                else:
                    project_usage_info['billing'] = {'billingEnabled': False, 'message': 'No billing account linked'}
            
            # Get compute instances
            if compute or summary:
                instances = GCloudClient.get_compute_instances(pid)
                project_usage_info['computeInstances'] = instances
                project_usage_info['computeInstanceCount'] = len(instances)
            
            # Get storage buckets
            if storage or summary:
                buckets = GCloudClient.get_storage_buckets(pid)
                project_usage_info['storageBuckets'] = buckets
                project_usage_info['storageBucketCount'] = len(buckets)
            
            # Get enabled services
            if services or summary:
                enabled_services = GCloudClient.get_service_usage(pid)
                project_usage_info['enabledServices'] = enabled_services
                project_usage_info['enabledServiceCount'] = len(enabled_services)
            
            # Get actively used services (services with resources)
            if active_services or summary:
                active_services_data = GCloudClient.get_active_services(pid)
                project_usage_info['activeServices'] = active_services_data.get('services', {})
                project_usage_info['activeServiceCount'] = active_services_data.get('serviceCount', 0)
            
            # Get quotas
            if quotas or summary:
                quota_list = GCloudClient.get_quotas(pid)
                project_usage_info['quotas'] = quota_list
            
            usage_data.append(project_usage_info)
        
        # Format output
        if output_format == 'json':
            click.echo(json.dumps(usage_data, indent=2, default=str))
        else:
            # Table format
            for usage_info in usage_data:
                click.echo(f"\n{'='*60}")
                click.echo(f"Project: {usage_info['projectId']} ({usage_info.get('projectName', 'N/A')})")
                click.echo(f"{'='*60}")
                
                # Billing information
                if 'billing' in usage_info:
                    billing = usage_info['billing']
                    click.echo("\nBilling:")
                    click.echo(f"  Enabled: {billing.get('billingEnabled', False)}")
                    if billing.get('billingAccountId'):
                        click.echo(f"  Account ID: {billing.get('billingAccountId')}")
                    if billing.get('billingAccountName'):
                        click.echo(f"  Account Name: {billing.get('billingAccountName')}")
                    if billing.get('message'):
                        click.echo(f"  Note: {billing.get('message')}")
                
                # Compute instances
                if 'computeInstances' in usage_info:
                    instance_count = usage_info.get('computeInstanceCount', 0)
                    click.echo(f"\nCompute Instances: {instance_count}")
                    if instance_count > 0 and (compute or not summary):
                        instances = usage_info['computeInstances']
                        for inst in instances[:10]:  # Show first 10
                            status = inst.get('status', 'UNKNOWN')
                            zone = inst.get('zone', '').split('/')[-1] if inst.get('zone') else 'N/A'
                            machine_type = inst.get('machineType', '').split('/')[-1] if inst.get('machineType') else 'N/A'
                            click.echo(f"  - {inst.get('name', 'N/A')} ({status}) | Zone: {zone} | Type: {machine_type}")
                        if len(instances) > 10:
                            click.echo(f"  ... and {len(instances) - 10} more")
                
                # Storage buckets
                if 'storageBuckets' in usage_info:
                    bucket_count = usage_info.get('storageBucketCount', 0)
                    click.echo(f"\nStorage Buckets: {bucket_count}")
                    if bucket_count > 0 and (storage or not summary):
                        buckets = usage_info['storageBuckets']
                        for bucket in buckets[:10]:  # Show first 10
                            bucket_name = bucket.get('name', bucket.get('id', 'N/A'))
                            location = bucket.get('location', 'N/A')
                            click.echo(f"  - {bucket_name} | Location: {location}")
                        if len(buckets) > 10:
                            click.echo(f"  ... and {len(buckets) - 10} more")
                
                # Enabled services
                if 'enabledServices' in usage_info:
                    service_count = usage_info.get('enabledServiceCount', 0)
                    click.echo(f"\nEnabled Services/APIs: {service_count}")
                    if service_count > 0 and (services or not summary):
                        enabled_services = usage_info['enabledServices']
                        for svc in enabled_services[:20]:  # Show first 20
                            svc_name = svc.get('name', svc.get('config', {}).get('name', 'N/A'))
                            click.echo(f"  - {svc_name}")
                        if len(enabled_services) > 20:
                            click.echo(f"  ... and {len(enabled_services) - 20} more")
                
                # Actively used services (services with resources)
                if 'activeServices' in usage_info:
                    active_count = usage_info.get('activeServiceCount', 0)
                    click.echo(f"\nActively Used Services (with resources): {active_count}")
                    if active_count > 0 and (active_services or not summary):
                        active_services_dict = usage_info['activeServices']
                        for service_id, service_info in active_services_dict.items():
                            service_name = service_info.get('name', service_id)
                            resources = service_info.get('resources', {})
                            click.echo(f"\n  {service_name} ({service_id}):")
                            
                            # Show resource counts
                            for resource_type, count in resources.items():
                                if resource_type != 'details' and isinstance(count, (int, float)):
                                    click.echo(f"    - {resource_type}: {count}")
                            
                            # Show resource details if available
                            if 'details' in resources and resources['details']:
                                click.echo(f"    Sample resources:")
                                for detail in resources['details'][:3]:  # Show first 3
                                    detail_str = ', '.join([f"{k}: {v}" for k, v in detail.items() if v])
                                    if detail_str:
                                        click.echo(f"      • {detail_str}")
                    elif active_count == 0:
                        click.echo("  No services with active resources found.")
                
                # Quotas
                if 'quotas' in usage_info:
                    quota_list = usage_info['quotas']
                    if quota_list:
                        click.echo(f"\nResource Quotas: {len(quota_list)}")
                        if quotas or not summary:
                            for quota in quota_list[:15]:  # Show first 15
                                quota_name = quota.get('metric', quota.get('name', 'N/A'))
                                limit = quota.get('limit', 'N/A')
                                usage = quota.get('usage', 'N/A')
                                service = quota.get('service', 'N/A')
                                click.echo(f"  - {quota_name}: {usage}/{limit} ({service})")
                            if len(quota_list) > 15:
                                click.echo(f"  ... and {len(quota_list) - 15} more")
                    else:
                        click.echo("\nResource Quotas: Not available")
                
                click.echo("")
        
        if output_format == 'table':
            click.echo(f"\nTotal projects analyzed: {len(usage_data)}", err=True)
    
    except GCloudError as e:
        click.echo(f"Error: {str(e)}", err=True)
        exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {str(e)}", err=True)
        exit(1)

