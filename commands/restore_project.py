"""Restore project command."""

import click
from typing import Optional

from utils.gcloud_client import GCloudClient, GCloudError
from utils.formatters import format_output


@click.command(name='restore')
@click.option('--project-id', help='Project ID to restore')
@click.option('--list', 'list_restorable', is_flag=True, help='List projects that can be restored')
@click.option('--org-id', help='Organization ID (for listing restorable projects)')
@click.option('--format', 'output_format', default='table', type=click.Choice(['table', 'json', 'csv']),
              help='Output format when listing (default: table)')
@click.option('--confirm', is_flag=True, help='Skip confirmation prompt')
def restore_project(project_id, list_restorable, org_id, output_format, confirm):
    """Restore a deleted GCP project."""
    try:
        # List restorable projects
        if list_restorable:
            click.echo("Fetching projects scheduled for deletion...", err=True)
            projects = GCloudClient.list_projects(org_id=org_id)
            
            restorable = [p for p in projects if p.get('lifecycleState') == 'DELETE_REQUESTED']
            
            if not restorable:
                click.echo("No projects found that can be restored.")
                return
            
            output = format_output(restorable, output_format)
            click.echo(output)
            
            if output_format == 'table':
                click.echo(f"\nTotal: {len(restorable)} project(s) can be restored", err=True)
            
            return
        
        # Restore specific project
        if not project_id:
            click.echo("Error: --project-id is required (or use --list to see restorable projects)", err=True)
            exit(1)
        
        # Check if project exists and is restorable
        existing = GCloudClient.get_project(project_id)
        if not existing:
            click.echo(f"Error: Project '{project_id}' not found.", err=True)
            exit(1)
        
        lifecycle_state = existing.get('lifecycleState', 'ACTIVE')
        if lifecycle_state == 'ACTIVE':
            click.echo(f"Project '{project_id}' is already active.", err=True)
            return
        elif lifecycle_state == 'DELETE_IN_PROGRESS':
            click.echo(f"Error: Project '{project_id}' is already being deleted and cannot be restored.", err=True)
            exit(1)
        elif lifecycle_state != 'DELETE_REQUESTED':
            click.echo(f"Error: Project '{project_id}' is not in a restorable state (current state: {lifecycle_state}).", err=True)
            exit(1)
        
        # Confirmation prompt
        if not confirm:
            click.echo(f"\nProject ID: {project_id}")
            click.echo(f"Project Name: {existing.get('name', 'N/A')}")
            
            if not click.confirm('\nRestore this project?'):
                click.echo("Cancelled.")
                return
        
        # Restore project
        click.echo(f"Restoring project '{project_id}'...", err=True)
        project = GCloudClient.undelete_project(project_id)
        
        click.echo("\nProject restored successfully!")
        click.echo(f"Project ID: {project.get('projectId')}")
        click.echo(f"Name: {project.get('name')}")
        click.echo(f"Lifecycle State: {project.get('lifecycleState')}")
    
    except GCloudError as e:
        click.echo(f"Error: {str(e)}", err=True)
        exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {str(e)}", err=True)
        exit(1)

