"""List projects command."""

import click
from datetime import datetime
from typing import Optional

from utils.gcloud_client import GCloudClient, GCloudError
from utils.filters import apply_filters
from utils.formatters import format_output, sort_projects
from utils.validators import validate_lifecycle_state, validate_labels, validate_date


@click.command(name='list')
@click.option('--org-id', help='Organization ID to filter projects')
@click.option('--state', help='Filter by lifecycle state (ACTIVE, DELETE_REQUESTED, DELETE_IN_PROGRESS)')
@click.option('--label', help='Filter by labels (format: key=value,key2=value2)')
@click.option('--created-after', help='Filter projects created after date (YYYY-MM-DD)')
@click.option('--created-before', help='Filter projects created before date (YYYY-MM-DD)')
@click.option('--search', help='Search term to match against project ID and name')
@click.option('--sort-by', default='date', type=click.Choice(['date', 'name', 'id', 'state']),
              help='Sort by field (default: date)')
@click.option('--sort-order', default='newest', type=click.Choice(['newest', 'oldest', 'a-z', 'z-a']),
              help='Sort order (default: newest for date, a-z for others)')
@click.option('--format', 'output_format', default='table', type=click.Choice(['table', 'json', 'csv']),
              help='Output format (default: table)')
@click.option('--columns', help='Comma-separated list of columns to display (for table/csv format)')
@click.option('--numbered', is_flag=True, help='Add row numbers to table output')
@click.option('--include-owner', is_flag=True, default=False, help='Include owner information (slower, requires additional API calls)')
def list_projects(org_id, state, label, created_after, created_before, search, sort_by, sort_order, output_format, columns, numbered, include_owner):
    """List GCP projects with optional filtering."""
    try:
        # Validate inputs
        if state:
            is_valid, error = validate_lifecycle_state(state)
            if not is_valid:
                click.echo(f"Error: {error}", err=True)
                return
        
        labels_dict = None
        if label:
            is_valid, error, labels_dict = validate_labels(label)
            if not is_valid:
                click.echo(f"Error: {error}", err=True)
                return
        
        created_after_dt = None
        if created_after:
            is_valid, error, created_after_dt = validate_date(created_after)
            if not is_valid:
                click.echo(f"Error: {error}", err=True)
                return
        
        created_before_dt = None
        if created_before:
            is_valid, error, created_before_dt = validate_date(created_before)
            if not is_valid:
                click.echo(f"Error: {error}", err=True)
                return
        
        # Fetch projects
        click.echo("Fetching projects...", err=True)
        
        # Progress callback for owner fetching
        def progress_callback(completed, total):
            click.echo(f"Fetching owners: {completed}/{total}...", err=True, nl=False)
            click.echo('\r', err=True)  # Return to start of line
        
        projects = GCloudClient.list_projects(
            org_id=org_id, 
            include_owners=include_owner,
            progress_callback=progress_callback if include_owner else None
        )
        
        if include_owner:
            click.echo("", err=True)  # Clear progress line
        
        if not projects:
            click.echo("No projects found.")
            return
        
        # Apply filters
        filtered_projects = apply_filters(
            projects,
            state=state,
            labels=labels_dict,
            created_after=created_after_dt,
            created_before=created_before_dt,
            search=search
        )
        
        # Sort projects
        reverse = (sort_order == 'newest' or sort_order == 'z-a')
        filtered_projects = sort_projects(filtered_projects, sort_by=sort_by, reverse=reverse)
        
        # Parse columns if provided
        columns_list = None
        if columns:
            columns_list = [col.strip() for col in columns.split(',')]
        
        # Show summary information
        if output_format == 'table':
            click.echo(f"\nShowing {len(filtered_projects)} of {len(projects)} project(s)", err=True)
            if state:
                click.echo(f"Filtered by state: {state}", err=True)
            if search:
                click.echo(f"Search term: {search}", err=True)
        
        # Format and output
        output = format_output(filtered_projects, output_format, columns_list, numbered=numbered)
        click.echo(output)
        
        if output_format == 'table':
            click.echo(f"\nTotal: {len(filtered_projects)} project(s)", err=True)
    
    except GCloudError as e:
        click.echo(f"Error: {str(e)}", err=True)
        exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {str(e)}", err=True)
        exit(1)

