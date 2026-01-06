"""Interactive menu-driven interface for project management."""

import os
import click
from typing import Optional, List, Dict
from utils.gcloud_client import GCloudClient, GCloudError
from utils.filters import apply_filters
from utils.formatters import format_output
from utils.validators import validate_project_id, validate_labels, validate_date
from datetime import datetime


def clear_screen():
    """Clear the screen (cross-platform)."""
    try:
        os.system('cls' if os.name == 'nt' else 'clear')
    except:
        pass  # If clearing fails, just continue


def show_main_menu():
    """Display the main menu."""
    clear_screen()
    click.echo("=" * 60)
    click.echo("  GCP Organization Project Manager")
    click.echo("=" * 60)
    click.echo("\nMain Menu:")
    click.echo("  1. List Projects")
    click.echo("  2. View Project Details")
    click.echo("  3. Create New Project")
    click.echo("  4. Update Project")
    click.echo("  5. Delete Project")
    click.echo("  6. Restore Deleted Project")
    click.echo("  7. Check Projects Scheduled for Deletion")
    click.echo("  8. View Project Usage & Services")
    click.echo("  9. Exit")
    click.echo()


def get_project_selection(projects: List[Dict], prompt: str = "Select a project") -> Optional[Dict]:
    """Let user select a project from a list."""
    if not projects:
        click.echo("No projects found.")
        return None
    
    click.echo(f"\n{prompt}:")
    for idx, project in enumerate(projects, 1):
        project_id = project.get('projectId', 'N/A')
        project_name = project.get('name', 'N/A')
        state = project.get('lifecycleState', 'ACTIVE')
        click.echo(f"  {idx}. {project_id} - {project_name} ({state})")
    
    try:
        choice = click.prompt("\nEnter project number", type=int)
        if 1 <= choice <= len(projects):
            return projects[choice - 1]
        else:
            click.echo("Invalid selection.")
            return None
    except (ValueError, click.Abort):
        return None


def handle_list_projects():
    """Interactive list projects."""
    clear_screen()
    click.echo("List Projects")
    click.echo("=" * 60)
    
    # Get organization ID (optional)
    org_id = click.prompt("Organization ID (press Enter to skip)", default="", show_default=False)
    org_id = org_id.strip() if org_id else None
    
    # Filter options
    click.echo("\nFilter Options (press Enter to skip):")
    state = click.prompt("Lifecycle State (ACTIVE/DELETE_REQUESTED/DELETE_IN_PROGRESS)", default="", show_default=False)
    state = state.strip().upper() if state else None
    
    label_str = click.prompt("Labels (format: key=value,key2=value2)", default="", show_default=False)
    labels = None
    if label_str:
        is_valid, error, labels = validate_labels(label_str)
        if not is_valid:
            click.echo(f"Error: {error}")
            click.pause()
            return
    
    search = click.prompt("Search term (project ID or name)", default="", show_default=False)
    search = search.strip() if search else None
    
    # Sorting option
    click.echo("\nSort Options:")
    sort_by = click.prompt("Sort by (date/name/id/state)", default="date", type=click.Choice(['date', 'name', 'id', 'state']))
    sort_reverse = click.prompt("Sort order (newest/first for date, a-z/z-a for others)", default="newest" if sort_by == 'date' else "a-z", type=click.Choice(['newest', 'oldest', 'a-z', 'z-a']))
    reverse = (sort_reverse == 'newest' or sort_reverse == 'z-a')
    
    # Output format
    output_format = click.prompt("Output format (table/json/csv)", default="table", type=click.Choice(['table', 'json', 'csv']))
    
    # Ask if user wants to include owner information
    include_owners = click.confirm("\nInclude owner information? (slower)", default=False)
    
    try:
        click.echo("\nFetching projects...")
        
        # Progress callback for owner fetching
        def progress_callback(completed, total):
            click.echo(f"Fetching owners: {completed}/{total}...", err=True, nl=False)
            click.echo('\r', err=True)  # Return to start of line
        
        projects = GCloudClient.list_projects(
            org_id=org_id, 
            include_owners=include_owners,
            progress_callback=progress_callback if include_owners else None
        )
        
        if include_owners:
            click.echo("", err=True)  # Clear progress line
        
        if not projects:
            click.echo("No projects found.")
            click.pause()
            return
        
        # Apply filters
        filtered_projects = apply_filters(
            projects,
            state=state,
            labels=labels,
            search=search
        )
        
        # Sort projects
        from utils.formatters import sort_projects
        filtered_projects = sort_projects(filtered_projects, sort_by=sort_by, reverse=reverse)
        
        # Pagination for table format
        if output_format == 'table' and len(filtered_projects) > 20:
            from utils.formatters import paginate_projects
            
            current_page = 1
            per_page = 20
            total_projects = len(filtered_projects)
            total_pages = (total_projects + per_page - 1) // per_page
            
            while True:
                clear_screen()
                click.echo("List Projects")
                click.echo("=" * 60)
                
                # Summary information
                click.echo(f"Total Projects: {total_projects}")
                if state:
                    click.echo(f"Filtered by State: {state}")
                if search:
                    click.echo(f"Search Term: {search}")
                click.echo(f"Sorted by: {sort_by} ({sort_reverse})")
                click.echo(f"Page {current_page} of {total_pages}")
                click.echo("=" * 60)
                
                # Get page to display
                paginated_projects, _, _ = paginate_projects(filtered_projects, page=current_page, per_page=per_page)
                
                # Display results
                output = format_output(paginated_projects, output_format, numbered=True)
                click.echo("\n" + output)
                
                # Calculate actual range for this page
                start_num = (current_page - 1) * per_page + 1
                end_num = min(current_page * per_page, total_projects)
                
                click.echo(f"\nShowing projects {start_num}-{end_num} of {total_projects}")
                click.echo("\n" + "=" * 60)
                click.echo("Navigation:")
                click.echo("  Enter project number ({}-{}) to view/manage it".format(start_num, end_num))
                if current_page > 1:
                    click.echo("  Enter 'p' or 'prev' for previous page")
                if current_page < total_pages:
                    click.echo("  Enter 'n' or 'next' for next page")
                click.echo("  Enter page number (1-{}) to jump to that page".format(total_pages))
                click.echo("  Enter 'a' or 'all' to view all projects (no pagination)")
                click.echo("  Press Enter to return to main menu")
                
                try:
                    choice = click.prompt("\nYour choice", default="", show_default=False).strip().lower()
                    
                    if not choice:
                        break
                    elif choice in ['p', 'prev']:
                        if current_page > 1:
                            current_page -= 1
                        continue
                    elif choice in ['n', 'next']:
                        if current_page < total_pages:
                            current_page += 1
                        continue
                    elif choice in ['a', 'all']:
                        # Show all projects without pagination
                        clear_screen()
                        click.echo("List Projects - All Projects")
                        click.echo("=" * 60)
                        click.echo(f"Showing all {total_projects} project(s)")
                        click.echo("=" * 60)
                        
                        output = format_output(filtered_projects, output_format, numbered=True)
                        click.echo("\n" + output)
                        click.echo(f"\nTotal: {total_projects} project(s)")
                        
                        click.echo("\n" + "=" * 60)
                        click.echo("Project Selection")
                        click.echo("=" * 60)
                        click.echo("\nOptions:")
                        click.echo("  Enter a project number (1-{}) to view/manage it".format(total_projects))
                        click.echo("  Or press Enter to return to main menu")
                        
                        try:
                            project_choice = click.prompt("\nSelect project number", default="", show_default=False)
                            if project_choice.strip():
                                project_num = int(project_choice.strip())
                                if 1 <= project_num <= total_projects:
                                    selected_project = filtered_projects[project_num - 1]
                                    handle_project_selection(selected_project)
                        except (ValueError, click.Abort):
                            pass
                        break
                    elif choice.isdigit():
                        page_num = int(choice)
                        if 1 <= page_num <= total_pages:
                            current_page = page_num
                            continue
                        elif start_num <= int(choice) <= end_num:
                            # Project number selected
                            project_num = int(choice)
                            selected_project = filtered_projects[project_num - 1]
                            handle_project_selection(selected_project)
                            break
                        else:
                            click.echo(f"Invalid page number. Please enter 1-{total_pages}")
                            click.pause()
                            continue
                    else:
                        # Try to parse as project number
                        try:
                            project_num = int(choice)
                            if start_num <= project_num <= end_num:
                                selected_project = filtered_projects[project_num - 1]
                                handle_project_selection(selected_project)
                                break
                            else:
                                click.echo(f"Invalid project number. Please enter {start_num}-{end_num}")
                                click.pause()
                                continue
                        except ValueError:
                            click.echo("Invalid input. Please try again.")
                            click.pause()
                            continue
                except (ValueError, click.Abort):
                    break
        else:
            # No pagination needed or non-table format
            if output_format == 'table':
                # Use numbered format for interactive mode
                output = format_output(filtered_projects, output_format, numbered=True)
                click.echo("\n" + output)
                click.echo(f"\nTotal: {len(filtered_projects)} project(s)")
                
                # Offer to select a project
                if len(filtered_projects) > 0:
                    click.echo("\n" + "=" * 60)
                    click.echo("Project Selection")
                    click.echo("=" * 60)
                    click.echo("\nOptions:")
                    click.echo("  Enter a project number (1-{}) to view/manage it".format(len(filtered_projects)))
                    click.echo("  Or press Enter to return to main menu")
                    
                    try:
                        choice = click.prompt("\nSelect project number", default="", show_default=False)
                        if choice.strip():
                            project_num = int(choice.strip())
                            if 1 <= project_num <= len(filtered_projects):
                                selected_project = filtered_projects[project_num - 1]
                                handle_project_selection(selected_project)
                            else:
                                click.echo(f"Invalid selection. Please enter a number between 1 and {len(filtered_projects)}")
                                click.pause()
                    except (ValueError, click.Abort):
                        pass
            else:
                output = format_output(filtered_projects, output_format)
                click.echo("\n" + output)
                click.pause()
    except GCloudError as e:
        click.echo(f"Error: {str(e)}")
        click.pause()


def handle_view_project_details():
    """Interactive view project details."""
    clear_screen()
    click.echo("View Project Details")
    click.echo("=" * 60)
    
    # Get project selection
    try:
        click.echo("\nFetching projects...")
        projects = GCloudClient.list_projects()
        
        project = get_project_selection(projects, "Select project to view")
        if not project:
            click.pause()
            return
        
        project_id = project.get('projectId')
        
        # Get detailed info
        click.echo(f"\nFetching details for {project_id}...")
        project_details = GCloudClient.get_project(project_id)
        
        if not project_details:
            click.echo("Project not found.")
            click.pause()
            return
        
        # Display details
        click.echo(f"\nProject Information:")
        click.echo(f"  Project ID:      {project_details.get('projectId', 'N/A')}")
        click.echo(f"  Project Number:  {project_details.get('projectNumber', 'N/A')}")
        click.echo(f"  Name:            {project_details.get('name', 'N/A')}")
        click.echo(f"  Lifecycle State: {project_details.get('lifecycleState', 'N/A')}")
        
        create_time = project_details.get('createTime', '')
        if create_time:
            try:
                dt = datetime.fromisoformat(create_time.replace('Z', '+00:00'))
                create_time = dt.strftime('%Y-%m-%d %H:%M:%S UTC')
            except:
                pass
        click.echo(f"  Created:         {create_time}")
        
        parent = project_details.get('parent', {})
        if parent:
            click.echo(f"  Parent Type:     {parent.get('type', 'N/A')}")
            click.echo(f"  Parent ID:       {parent.get('id', 'N/A')}")
        
        labels = project_details.get('labels', {})
        if labels:
            click.echo(f"  Labels:")
            for key, value in sorted(labels.items()):
                click.echo(f"    {key}: {value}")
        
        click.pause()
    except GCloudError as e:
        click.echo(f"Error: {str(e)}")
        click.pause()


def handle_create_project():
    """Interactive create project."""
    clear_screen()
    click.echo("Create New Project")
    click.echo("=" * 60)
    
    project_id = click.prompt("Project ID", type=str)
    is_valid, error = validate_project_id(project_id)
    if not is_valid:
        click.echo(f"Error: {error}")
        click.pause()
        return
    
    name = click.prompt("Project Name", type=str)
    
    org_id = click.prompt("Organization ID (press Enter to skip)", default="", show_default=False)
    org_id = org_id.strip() if org_id else None
    
    folder_id = click.prompt("Folder ID (press Enter to skip)", default="", show_default=False)
    folder_id = folder_id.strip() if folder_id else None
    
    label_str = click.prompt("Labels (format: key=value,key2=value2, press Enter to skip)", default="", show_default=False)
    labels = None
    if label_str:
        is_valid, error, labels = validate_labels(label_str)
        if not is_valid:
            click.echo(f"Error: {error}")
            click.pause()
            return
    
    # Confirmation
    click.echo(f"\nProject ID: {project_id}")
    click.echo(f"Project Name: {name}")
    if org_id:
        click.echo(f"Organization ID: {org_id}")
    if folder_id:
        click.echo(f"Folder ID: {folder_id}")
    if labels:
        click.echo(f"Labels: {labels}")
    
    if not click.confirm("\nCreate this project?"):
        click.echo("Cancelled.")
        click.pause()
        return
    
    try:
        click.echo(f"\nCreating project '{project_id}'...")
        project = GCloudClient.create_project(
            project_id=project_id,
            name=name,
            org_id=org_id,
            folder_id=folder_id,
            labels=labels
        )
        
        click.echo("\nProject created successfully!")
        click.echo(f"Project ID: {project.get('projectId')}")
        click.echo(f"Project Number: {project.get('projectNumber')}")
        click.pause()
    except GCloudError as e:
        click.echo(f"Error: {str(e)}")
        click.pause()


def handle_update_project():
    """Interactive update project."""
    clear_screen()
    click.echo("Update Project")
    click.echo("=" * 60)
    
    try:
        projects = GCloudClient.list_projects()
        project = get_project_selection(projects, "Select project to update")
        if not project:
            click.pause()
            return
        
        project_id = project.get('projectId')
        
        click.echo(f"\nUpdating project: {project_id}")
        click.echo("(Press Enter to skip a field)")
        
        name = click.prompt("New Project Name", default="", show_default=False)
        name = name.strip() if name else None
        
        label_str = click.prompt("Labels to update (format: key=value,key2=value2)", default="", show_default=False)
        labels = None
        if label_str:
            is_valid, error, labels = validate_labels(label_str)
            if not is_valid:
                click.echo(f"Error: {error}")
                click.pause()
                return
        
        if not name and not labels:
            click.echo("Nothing to update.")
            click.pause()
            return
        
        if not click.confirm("\nUpdate this project?"):
            click.echo("Cancelled.")
            click.pause()
            return
        
        click.echo(f"\nUpdating project '{project_id}'...")
        updated = GCloudClient.update_project(project_id=project_id, name=name, labels=labels)
        
        click.echo("\nProject updated successfully!")
        click.echo(f"Project ID: {updated.get('projectId')}")
        click.pause()
    except GCloudError as e:
        click.echo(f"Error: {str(e)}")
        click.pause()


def handle_delete_project():
    """Interactive delete project."""
    clear_screen()
    click.echo("Delete Project")
    click.echo("=" * 60)
    
    try:
        projects = GCloudClient.list_projects()
        project = get_project_selection(projects, "Select project to delete")
        if not project:
            click.pause()
            return
        
        project_id = project.get('projectId')
        project_name = project.get('name', 'N/A')
        
        # Check if project exists and get details
        existing = GCloudClient.get_project(project_id)
        if not existing:
            click.echo(f"Project '{project_id}' not found.")
            click.pause()
            return
        
        lifecycle_state = existing.get('lifecycleState', 'ACTIVE')
        if lifecycle_state == 'DELETE_IN_PROGRESS':
            click.echo(f"Project '{project_id}' is already being deleted.")
            click.pause()
            return
        elif lifecycle_state == 'DELETE_REQUESTED':
            click.echo(f"Project '{project_id}' is already scheduled for deletion.")
            click.pause()
            return
        
        click.echo("\nWARNING: This will delete the project and all its resources!")
        click.echo(f"Project ID: {project_id}")
        click.echo(f"Project Name: {project_name}")
        
        if not click.confirm("\nAre you sure you want to delete this project?"):
            click.echo("Cancelled.")
            click.pause()
            return
        
        click.echo(f"\nDeleting project '{project_id}'...")
        GCloudClient.delete_project(project_id)
        
        click.echo(f"\nProject '{project_id}' has been scheduled for deletion.")
        click.pause()
    except GCloudError as e:
        click.echo(f"Error: {str(e)}")
        click.pause()


def handle_restore_project():
    """Interactive restore project."""
    clear_screen()
    click.echo("Restore Deleted Project")
    click.echo("=" * 60)
    
    try:
        click.echo("\nFetching projects scheduled for deletion...")
        projects = GCloudClient.list_projects()
        restorable = [p for p in projects if p.get('lifecycleState') == 'DELETE_REQUESTED']
        
        if not restorable:
            click.echo("No projects found that can be restored.")
            click.pause()
            return
        
        project = get_project_selection(restorable, "Select project to restore")
        if not project:
            click.pause()
            return
        
        project_id = project.get('projectId')
        
        if not click.confirm(f"\nRestore project '{project_id}'?"):
            click.echo("Cancelled.")
            click.pause()
            return
        
        click.echo(f"\nRestoring project '{project_id}'...")
        restored = GCloudClient.undelete_project(project_id)
        
        click.echo("\nProject restored successfully!")
        click.echo(f"Project ID: {restored.get('projectId')}")
        click.pause()
    except GCloudError as e:
        click.echo(f"Error: {str(e)}")
        click.pause()


def handle_check_deletion():
    """Interactive check deletion."""
    clear_screen()
    click.echo("Check Projects Scheduled for Deletion")
    click.echo("=" * 60)
    
    org_id = click.prompt("Organization ID (press Enter to skip)", default="", show_default=False)
    org_id = org_id.strip() if org_id else None
    
    try:
        click.echo("\nFetching projects...")
        projects = GCloudClient.list_projects(org_id=org_id, include_owners=False)
        
        deletion_states = ['DELETE_REQUESTED', 'DELETE_IN_PROGRESS']
        deletion_projects = [p for p in projects if p.get('lifecycleState', '').upper() in deletion_states]
        
        if not deletion_projects:
            click.echo("No projects found scheduled for deletion.")
            click.pause()
            return
        
        output = format_output(deletion_projects, 'table')
        click.echo("\n" + output)
        click.echo(f"\nTotal: {len(deletion_projects)} project(s) scheduled for deletion")
        click.pause()
    except GCloudError as e:
        click.echo(f"Error: {str(e)}")
        click.pause()


def handle_project_selection(project: Dict):
    """Handle project selection and show management options."""
    project_id = project.get('projectId')
    project_name = project.get('name', 'N/A')
    
    clear_screen()
    click.echo("=" * 60)
    click.echo(f"Selected Project: {project_id}")
    click.echo(f"Name: {project_name}")
    click.echo("=" * 60)
    
    click.echo("\nWhat would you like to do?")
    click.echo("  1. View Project Details")
    click.echo("  2. View Project Usage & Services")
    click.echo("  3. Update Project")
    click.echo("  4. Delete Project")
    click.echo("  5. Return to Main Menu")
    
    try:
        choice = click.prompt("\nSelect an option", type=int)
        
        if choice == 1:
            # View project details
            clear_screen()
            project_details = GCloudClient.get_project(project_id)
            if project_details:
                click.echo(f"\nProject Information:")
                click.echo(f"  Project ID:      {project_details.get('projectId', 'N/A')}")
                click.echo(f"  Project Number:  {project_details.get('projectNumber', 'N/A')}")
                click.echo(f"  Name:            {project_details.get('name', 'N/A')}")
                click.echo(f"  Lifecycle State: {project_details.get('lifecycleState', 'N/A')}")
                
                create_time = project_details.get('createTime', '')
                if create_time:
                    try:
                        dt = datetime.fromisoformat(create_time.replace('Z', '+00:00'))
                        create_time = dt.strftime('%Y-%m-%d %H:%M:%S UTC')
                    except:
                        pass
                click.echo(f"  Created:         {create_time}")
                
                parent = project_details.get('parent', {})
                if parent:
                    click.echo(f"  Parent Type:     {parent.get('type', 'N/A')}")
                    click.echo(f"  Parent ID:       {parent.get('id', 'N/A')}")
                
                labels = project_details.get('labels', {})
                if labels:
                    click.echo(f"  Labels:")
                    for key, value in sorted(labels.items()):
                        click.echo(f"    {key}: {value}")
            click.pause()
        
        elif choice == 2:
            # View usage
            clear_screen()
            click.echo(f"Gathering usage data for {project_id}...")
            
            usage_info = {
                'projectId': project_id,
                'projectName': project_name
            }
            
            # Get usage data (similar to handle_view_usage)
            billing_info = GCloudClient.get_billing_account(project_id)
            if billing_info:
                usage_info['billing'] = {
                    'billingAccountId': billing_info.get('billingAccountId', 'N/A'),
                    'billingAccountName': billing_info.get('billingAccountName', 'N/A'),
                    'billingEnabled': billing_info.get('billingEnabled', False)
                }
            else:
                usage_info['billing'] = {'billingEnabled': False, 'message': 'No billing account linked'}
            
            instances = GCloudClient.get_compute_instances(project_id)
            usage_info['computeInstances'] = instances
            usage_info['computeInstanceCount'] = len(instances)
            
            buckets = GCloudClient.get_storage_buckets(project_id)
            usage_info['storageBuckets'] = buckets
            usage_info['storageBucketCount'] = len(buckets)
            
            enabled_services = GCloudClient.get_service_usage(project_id)
            usage_info['enabledServices'] = enabled_services
            usage_info['enabledServiceCount'] = len(enabled_services)
            
            active_services_data = GCloudClient.get_active_services(project_id)
            usage_info['activeServices'] = active_services_data.get('services', {})
            usage_info['activeServiceCount'] = active_services_data.get('serviceCount', 0)
            
            # Display usage
            click.echo(f"\n{'='*60}")
            click.echo(f"Project: {usage_info['projectId']} ({usage_info.get('projectName', 'N/A')})")
            click.echo(f"{'='*60}")
            
            billing = usage_info['billing']
            click.echo("\nBilling:")
            click.echo(f"  Enabled: {billing.get('billingEnabled', False)}")
            if billing.get('billingAccountId') and billing.get('billingAccountId') != 'N/A':
                click.echo(f"  Account ID: {billing.get('billingAccountId')}")
            
            click.echo(f"\nCompute Instances: {usage_info.get('computeInstanceCount', 0)}")
            click.echo(f"Storage Buckets: {usage_info.get('storageBucketCount', 0)}")
            click.echo(f"Enabled Services/APIs: {usage_info.get('enabledServiceCount', 0)}")
            
            active_count = usage_info.get('activeServiceCount', 0)
            click.echo(f"\nActively Used Services: {active_count}")
            if active_count > 0:
                active_services_dict = usage_info['activeServices']
                for service_id, service_info in active_services_dict.items():
                    service_name = service_info.get('name', service_id)
                    resources = service_info.get('resources', {})
                    click.echo(f"\n  {service_name}:")
                    for resource_type, count in resources.items():
                        if resource_type != 'details' and isinstance(count, (int, float)):
                            click.echo(f"    - {resource_type}: {count}")
            
            click.pause()
        
        elif choice == 3:
            # Update project
            clear_screen()
            click.echo(f"Updating project: {project_id}")
            click.echo("(Press Enter to skip a field)")
            
            name = click.prompt("New Project Name", default="", show_default=False)
            name = name.strip() if name else None
            
            label_str = click.prompt("Labels to update (format: key=value,key2=value2)", default="", show_default=False)
            labels = None
            if label_str:
                is_valid, error, labels = validate_labels(label_str)
                if not is_valid:
                    click.echo(f"Error: {error}")
                    click.pause()
                    return
            
            if not name and not labels:
                click.echo("Nothing to update.")
                click.pause()
                return
            
            if not click.confirm("\nUpdate this project?"):
                click.echo("Cancelled.")
                click.pause()
                return
            
            click.echo(f"\nUpdating project '{project_id}'...")
            updated = GCloudClient.update_project(project_id=project_id, name=name, labels=labels)
            
            click.echo("\nProject updated successfully!")
            click.echo(f"Project ID: {updated.get('projectId')}")
            click.pause()
        
        elif choice == 4:
            # Delete project
            clear_screen()
            existing = GCloudClient.get_project(project_id)
            if not existing:
                click.echo(f"Project '{project_id}' not found.")
                click.pause()
                return
            
            lifecycle_state = existing.get('lifecycleState', 'ACTIVE')
            if lifecycle_state == 'DELETE_IN_PROGRESS':
                click.echo(f"Project '{project_id}' is already being deleted.")
                click.pause()
                return
            elif lifecycle_state == 'DELETE_REQUESTED':
                click.echo(f"Project '{project_id}' is already scheduled for deletion.")
                click.pause()
                return
            
            click.echo("\nWARNING: This will delete the project and all its resources!")
            click.echo(f"Project ID: {project_id}")
            click.echo(f"Project Name: {project_name}")
            
            if not click.confirm("\nAre you sure you want to delete this project?"):
                click.echo("Cancelled.")
                click.pause()
                return
            
            click.echo(f"\nDeleting project '{project_id}'...")
            GCloudClient.delete_project(project_id)
            
            click.echo(f"\nProject '{project_id}' has been scheduled for deletion.")
            click.pause()
        
        elif choice == 5:
            # Return to main menu
            return
        
    except (ValueError, click.Abort):
        pass


def handle_view_usage():
    """Interactive view project usage."""
    clear_screen()
    click.echo("View Project Usage & Services")
    click.echo("=" * 60)
    
    try:
        projects = GCloudClient.list_projects()
        project = get_project_selection(projects, "Select project to view usage")
        if not project:
            click.pause()
            return
        
        project_id = project.get('projectId')
        
        click.echo(f"\nGathering usage data for {project_id}...")
        
        # Get usage data
        usage_info = {
            'projectId': project_id,
            'projectName': project.get('name', 'N/A')
        }
        
        # Billing
        billing_info = GCloudClient.get_billing_account(project_id)
        if billing_info:
            usage_info['billing'] = {
                'billingAccountId': billing_info.get('billingAccountId', 'N/A'),
                'billingAccountName': billing_info.get('billingAccountName', 'N/A'),
                'billingEnabled': billing_info.get('billingEnabled', False)
            }
        else:
            usage_info['billing'] = {'billingEnabled': False, 'message': 'No billing account linked'}
        
        # Compute instances
        instances = GCloudClient.get_compute_instances(project_id)
        usage_info['computeInstances'] = instances
        usage_info['computeInstanceCount'] = len(instances)
        
        # Storage buckets
        buckets = GCloudClient.get_storage_buckets(project_id)
        usage_info['storageBuckets'] = buckets
        usage_info['storageBucketCount'] = len(buckets)
        
        # Enabled services
        enabled_services = GCloudClient.get_service_usage(project_id)
        usage_info['enabledServices'] = enabled_services
        usage_info['enabledServiceCount'] = len(enabled_services)
        
        # Active services
        active_services_data = GCloudClient.get_active_services(project_id)
        usage_info['activeServices'] = active_services_data.get('services', {})
        usage_info['activeServiceCount'] = active_services_data.get('serviceCount', 0)
        
        # Display usage
        click.echo(f"\n{'='*60}")
        click.echo(f"Project: {usage_info['projectId']} ({usage_info.get('projectName', 'N/A')})")
        click.echo(f"{'='*60}")
        
        # Billing
        billing = usage_info['billing']
        click.echo("\nBilling:")
        click.echo(f"  Enabled: {billing.get('billingEnabled', False)}")
        if billing.get('billingAccountId') and billing.get('billingAccountId') != 'N/A':
            click.echo(f"  Account ID: {billing.get('billingAccountId')}")
        if billing.get('billingAccountName') and billing.get('billingAccountName') != 'N/A':
            click.echo(f"  Account Name: {billing.get('billingAccountName')}")
        
        # Compute instances
        click.echo(f"\nCompute Instances: {usage_info.get('computeInstanceCount', 0)}")
        
        # Storage buckets
        click.echo(f"Storage Buckets: {usage_info.get('storageBucketCount', 0)}")
        
        # Enabled services
        click.echo(f"Enabled Services/APIs: {usage_info.get('enabledServiceCount', 0)}")
        
        # Active services
        active_count = usage_info.get('activeServiceCount', 0)
        click.echo(f"\nActively Used Services: {active_count}")
        if active_count > 0:
            active_services_dict = usage_info['activeServices']
            for service_id, service_info in active_services_dict.items():
                service_name = service_info.get('name', service_id)
                resources = service_info.get('resources', {})
                click.echo(f"\n  {service_name}:")
                for resource_type, count in resources.items():
                    if resource_type != 'details' and isinstance(count, (int, float)):
                        click.echo(f"    - {resource_type}: {count}")
        
        click.pause()
    except GCloudError as e:
        click.echo(f"Error: {str(e)}")
        click.pause()


@click.command(name='interactive')
def interactive_mode():
    """Launch interactive menu-driven interface."""
    try:
        while True:
            show_main_menu()
            choice = click.prompt("Select an option", type=int)
            
            if choice == 1:
                handle_list_projects()
            elif choice == 2:
                handle_view_project_details()
            elif choice == 3:
                handle_create_project()
            elif choice == 4:
                handle_update_project()
            elif choice == 5:
                handle_delete_project()
            elif choice == 6:
                handle_restore_project()
            elif choice == 7:
                handle_check_deletion()
            elif choice == 8:
                handle_view_usage()
            elif choice == 9:
                click.echo("\nGoodbye!")
                break
            else:
                click.echo("Invalid option. Please try again.")
                click.pause()
    except (KeyboardInterrupt, click.Abort):
        click.echo("\n\nOperation cancelled.")
    except Exception as e:
        click.echo(f"\nError: {str(e)}")

