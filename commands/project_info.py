"""Project info command."""

import click
import json
from typing import Optional

from utils.gcloud_client import GCloudClient, GCloudError


@click.command(name='info')
@click.option('--project-id', required=True, help='Project ID')
@click.option('--format', 'output_format', default='table', type=click.Choice(['table', 'json']),
              help='Output format (default: table)')
def project_info(project_id, output_format):
    """Get detailed information about a project."""
    try:
        project = GCloudClient.get_project(project_id)
        
        if not project:
            click.echo(f"Error: Project '{project_id}' not found.", err=True)
            exit(1)
        
        if output_format == 'json':
            click.echo(json.dumps(project, indent=2, default=str))
        else:
            # Table format
            click.echo(f"\nProject Information:")
            click.echo(f"  Project ID:      {project.get('projectId', 'N/A')}")
            click.echo(f"  Project Number:  {project.get('projectNumber', 'N/A')}")
            click.echo(f"  Name:            {project.get('name', 'N/A')}")
            click.echo(f"  Lifecycle State: {project.get('lifecycleState', 'N/A')}")
            
            create_time = project.get('createTime', '')
            if create_time:
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(create_time.replace('Z', '+00:00'))
                    create_time = dt.strftime('%Y-%m-%d %H:%M:%S UTC')
                except (ValueError, AttributeError):
                    pass
            click.echo(f"  Created:         {create_time}")
            
            parent = project.get('parent', {})
            if parent:
                click.echo(f"  Parent Type:     {parent.get('type', 'N/A')}")
                click.echo(f"  Parent ID:      {parent.get('id', 'N/A')}")
            
            labels = project.get('labels', {})
            if labels:
                click.echo(f"  Labels:")
                for key, value in sorted(labels.items()):
                    click.echo(f"    {key}: {value}")
            else:
                click.echo(f"  Labels:          None")
    
    except GCloudError as e:
        click.echo(f"Error: {str(e)}", err=True)
        exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {str(e)}", err=True)
        exit(1)

