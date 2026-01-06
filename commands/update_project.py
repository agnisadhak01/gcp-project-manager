"""Update project command."""

import click
from typing import Optional

from utils.gcloud_client import GCloudClient, GCloudError
from utils.validators import validate_labels


@click.command(name='update')
@click.option('--project-id', required=True, help='Project ID to update')
@click.option('--name', help='New project name')
@click.option('--label', help='Labels to update (format: key=value,key2=value2)')
@click.option('--confirm', is_flag=True, help='Skip confirmation prompt')
def update_project(project_id, name, label, confirm):
    """Update project metadata."""
    try:
        # Check if project exists
        existing = GCloudClient.get_project(project_id)
        if not existing:
            click.echo(f"Error: Project '{project_id}' not found.", err=True)
            exit(1)
        
        # Validate labels if provided
        labels_dict = None
        if label:
            is_valid, error, labels_dict = validate_labels(label)
            if not is_valid:
                click.echo(f"Error: {error}", err=True)
                exit(1)
        
        # Check if there's anything to update
        if not name and not labels_dict:
            click.echo("Error: Nothing to update. Specify --name or --label", err=True)
            exit(1)
        
        # Confirmation prompt
        if not confirm:
            click.echo(f"\nProject ID: {project_id}")
            if name:
                click.echo(f"New Name: {name}")
            if labels_dict:
                click.echo(f"Labels to update: {labels_dict}")
            
            if not click.confirm('\nUpdate this project?'):
                click.echo("Cancelled.")
                return
        
        # Update project
        click.echo(f"Updating project '{project_id}'...", err=True)
        project = GCloudClient.update_project(
            project_id=project_id,
            name=name,
            labels=labels_dict
        )
        
        click.echo("\nProject updated successfully!")
        click.echo(f"Project ID: {project.get('projectId')}")
        click.echo(f"Name: {project.get('name')}")
        if project.get('labels'):
            click.echo(f"Labels: {project.get('labels')}")
    
    except GCloudError as e:
        click.echo(f"Error: {str(e)}", err=True)
        exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {str(e)}", err=True)
        exit(1)

