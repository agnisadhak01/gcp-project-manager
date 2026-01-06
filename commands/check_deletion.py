"""Check deletion status command."""

import click
from typing import Optional

from utils.gcloud_client import GCloudClient, GCloudError
from utils.formatters import format_output


@click.command(name='check-deletion')
@click.option('--org-id', help='Organization ID to check projects')
@click.option('--format', 'output_format', default='table', type=click.Choice(['table', 'json', 'csv']),
              help='Output format (default: table)')
def check_deletion(org_id, output_format):
    """Check projects scheduled for deletion."""
    try:
        click.echo("Fetching projects...", err=True)
        projects = GCloudClient.list_projects(org_id=org_id)
        
        # Filter projects in deletion states
        deletion_states = ['DELETE_REQUESTED', 'DELETE_IN_PROGRESS']
        deletion_projects = [
            p for p in projects
            if p.get('lifecycleState', '').upper() in deletion_states
        ]
        
        if not deletion_projects:
            click.echo("No projects found scheduled for deletion.")
            return
        
        # Sort by state and creation time
        deletion_projects.sort(
            key=lambda x: (
                x.get('lifecycleState', ''),
                x.get('createTime', '')
            )
        )
        
        # Format output
        output = format_output(deletion_projects, output_format)
        click.echo(output)
        
        if output_format == 'table':
            click.echo(f"\nTotal: {len(deletion_projects)} project(s) scheduled for deletion", err=True)
            
            # Summary by state
            requested = sum(1 for p in deletion_projects if p.get('lifecycleState') == 'DELETE_REQUESTED')
            in_progress = sum(1 for p in deletion_projects if p.get('lifecycleState') == 'DELETE_IN_PROGRESS')
            
            if requested > 0:
                click.echo(f"  - {requested} project(s) scheduled for deletion (DELETE_REQUESTED)", err=True)
            if in_progress > 0:
                click.echo(f"  - {in_progress} project(s) being deleted (DELETE_IN_PROGRESS)", err=True)
    
    except GCloudError as e:
        click.echo(f"Error: {str(e)}", err=True)
        exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {str(e)}", err=True)
        exit(1)

