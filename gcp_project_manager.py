#!/usr/bin/env python3
"""GCP Organization Project Manager CLI - Main entry point."""

import sys
import click
from utils.gcloud_client import GCloudClient, GCloudError

# Import commands
from commands.list_projects import list_projects
from commands.create_project import create_project
from commands.update_project import update_project
from commands.delete_project import delete_project
from commands.restore_project import restore_project
from commands.check_deletion import check_deletion
from commands.project_info import project_info
from commands.project_usage import project_usage
from commands.interactive import interactive_mode


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """
    GCP Organization Project Manager CLI
    
    A comprehensive tool for managing Google Cloud Platform projects
    across an entire organization.
    """
    # Check gcloud installation and authentication
    if not GCloudClient.check_gcloud_installed():
        gcloud_path = GCloudClient.find_gcloud_path()
        if gcloud_path:
            click.echo(
                f"Error: Found gcloud at {gcloud_path} but it failed to execute.\n"
                "Please verify the installation is complete.",
                err=True
            )
        else:
            click.echo(
                "Error: gcloud CLI is not installed or not found in PATH.\n\n"
                "Troubleshooting steps:\n"
                "1. Ensure Google Cloud SDK is installed: https://cloud.google.com/sdk/docs/install\n"
                "2. If you just added PATH variables, RESTART your terminal/command prompt\n"
                "3. Verify gcloud is accessible by running: gcloud --version\n"
                "4. Check that these paths exist:\n"
                "   - C:\\Program Files\\Google\\Cloud SDK\\google-cloud-sdk\\bin\n"
                "   - C:\\Program Files (x86)\\Google\\Cloud SDK\\google-cloud-sdk\\bin",
                err=True
            )
        sys.exit(1)
    
    if not GCloudClient.check_authenticated():
        click.echo(
            "Warning: Not authenticated with gcloud.\n"
            "Please run: gcloud auth login",
            err=True
        )
        # Don't exit, allow some commands to work (like help)


# Register commands
cli.add_command(list_projects)
cli.add_command(create_project)
cli.add_command(update_project)
cli.add_command(delete_project)
cli.add_command(restore_project)
cli.add_command(check_deletion)
cli.add_command(project_info)
cli.add_command(project_usage)
cli.add_command(interactive_mode)


if __name__ == '__main__':
    try:
        # If no command provided, launch interactive mode
        if len(sys.argv) == 1:
            interactive_mode()
        else:
            cli()
    except KeyboardInterrupt:
        click.echo("\n\nOperation cancelled by user.", err=True)
        sys.exit(130)
    except Exception as e:
        click.echo(f"\nUnexpected error: {str(e)}", err=True)
        sys.exit(1)

