"""Create project command."""

import click
from typing import Optional

from utils.gcloud_client import GCloudClient, GCloudError
from utils.validators import validate_project_id, validate_organization_id, validate_labels


@click.command(name='create')
@click.option('--project-id', required=True, help='Project ID (must be unique)')
@click.option('--name', required=True, help='Project name')
@click.option('--org-id', help='Organization ID (parent)')
@click.option('--folder-id', help='Folder ID (parent, takes precedence over org-id)')
@click.option('--label', help='Labels (format: key=value,key2=value2)')
@click.option('--confirm', is_flag=True, help='Skip confirmation prompt')
def create_project(project_id, name, org_id, folder_id, label, confirm):
    """Create a new GCP project."""
    try:
        # Validate inputs
        is_valid, error = validate_project_id(project_id)
        if not is_valid:
            click.echo(f"Error: {error}", err=True)
            exit(1)
        
        if org_id:
            is_valid, error = validate_organization_id(org_id)
            if not is_valid:
                click.echo(f"Error: {error}", err=True)
                exit(1)
        
        labels_dict = None
        if label:
            is_valid, error, labels_dict = validate_labels(label)
            if not is_valid:
                click.echo(f"Error: {error}", err=True)
                exit(1)
        
        # Confirmation prompt
        if not confirm:
            click.echo(f"\nProject ID: {project_id}")
            click.echo(f"Project Name: {name}")
            if org_id:
                click.echo(f"Organization ID: {org_id}")
            if folder_id:
                click.echo(f"Folder ID: {folder_id}")
            if labels_dict:
                click.echo(f"Labels: {labels_dict}")
            
            if not click.confirm('\nCreate this project?'):
                click.echo("Cancelled.")
                return
        
        # Check if project already exists
        existing = GCloudClient.get_project(project_id)
        if existing:
            click.echo(f"Error: Project '{project_id}' already exists.", err=True)
            exit(1)
        
        # Create project
        click.echo(f"Creating project '{project_id}'...", err=True)
        project = GCloudClient.create_project(
            project_id=project_id,
            name=name,
            org_id=org_id,
            folder_id=folder_id,
            labels=labels_dict
        )
        
        click.echo("\nProject created successfully!")
        click.echo(f"Project ID: {project.get('projectId')}")
        click.echo(f"Project Number: {project.get('projectNumber')}")
        click.echo(f"Name: {project.get('name')}")
    
    except GCloudError as e:
        click.echo(f"Error: {str(e)}", err=True)
        exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {str(e)}", err=True)
        exit(1)

