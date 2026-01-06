"""Delete project command."""

import click
from typing import Optional

from utils.gcloud_client import GCloudClient, GCloudError


@click.command(name='delete')
@click.option('--project-id', required=True, help='Project ID to delete')
@click.option('--confirm', is_flag=True, help='Skip confirmation prompt')
@click.option('--dry-run', is_flag=True, help='Show what would be deleted without actually deleting')
def delete_project(project_id, confirm, dry_run):
    """Delete a GCP project."""
    try:
        # Check if project exists
        existing = GCloudClient.get_project(project_id)
        if not existing:
            click.echo(f"Error: Project '{project_id}' not found.", err=True)
            exit(1)
        
        # Check lifecycle state
        lifecycle_state = existing.get('lifecycleState', 'ACTIVE')
        if lifecycle_state == 'DELETE_IN_PROGRESS':
            click.echo(f"Project '{project_id}' is already being deleted.", err=True)
            return
        elif lifecycle_state == 'DELETE_REQUESTED':
            click.echo(f"Project '{project_id}' is already scheduled for deletion.", err=True)
            return
        
        # Dry run mode
        if dry_run:
            click.echo("\n[DRY RUN] Would delete:")
            click.echo(f"  Project ID: {project_id}")
            click.echo(f"  Project Name: {existing.get('name', 'N/A')}")
            click.echo(f"  Project Number: {existing.get('projectNumber', 'N/A')}")
            click.echo("\nRun without --dry-run to actually delete.")
            return
        
        # Confirmation prompt
        if not confirm:
            click.echo("\nWARNING: This will delete the project and all its resources!")
            click.echo(f"Project ID: {project_id}")
            click.echo(f"Project Name: {existing.get('name', 'N/A')}")
            click.echo(f"Project Number: {existing.get('projectNumber', 'N/A')}")
            
            if not click.confirm('\nAre you sure you want to delete this project?'):
                click.echo("Cancelled.")
                return
        
        # Delete project
        click.echo(f"Deleting project '{project_id}'...", err=True)
        GCloudClient.delete_project(project_id)
        
        click.echo(f"\nProject '{project_id}' has been scheduled for deletion.")
        click.echo("Note: Deletion may take some time to complete.")
    
    except GCloudError as e:
        click.echo(f"Error: {str(e)}", err=True)
        exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {str(e)}", err=True)
        exit(1)

