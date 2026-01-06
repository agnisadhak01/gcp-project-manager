# GCP Organization Project Manager CLI

A comprehensive command-line tool for managing Google Cloud Platform projects across an entire organization using the `gcloud` CLI.

## Features

- **Interactive Menu Mode**: Easy-to-use menu-driven interface - just run the tool and select options
- **List Projects**: List and filter projects by state, labels, date, and search terms
- **Create Projects**: Create new projects with validation and confirmation
- **Update Projects**: Update project metadata and labels
- **Delete Projects**: Delete projects with safety checks and confirmation
- **Restore Projects**: Restore projects scheduled for deletion
- **Check Deletion**: View projects scheduled for deletion
- **Project Info**: Get detailed information about a project
- **Project Usage**: Get usage statistics including billing, compute instances, storage, services, and quotas
- **Organization Support**: Manage projects across entire organization
- **Multiple Output Formats**: Table, JSON, and CSV output formats

## Prerequisites

- Python 3.7 or higher
- Google Cloud SDK (`gcloud` CLI) installed and configured
- Authenticated with `gcloud auth login`
- Appropriate GCP permissions for project management operations

## Installation

1. Clone or download this repository

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Make the script executable (optional, for Unix/Linux/Mac):
```bash
chmod +x gcp_project_manager.py
```

## Usage

### Interactive Mode (Recommended)

Simply run the tool without any commands to launch the interactive menu:

```bash
python gcp_project_manager.py
```

Or if made executable:
```bash
./gcp_project_manager.py
```

This will display a menu where you can:
- Select options using numbers (1-9)
- Navigate through prompts
- Manage projects without remembering command syntax

### Command-Line Mode

For scripting and automation, you can use commands directly:

```bash
python gcp_project_manager.py <command> [options]
```

Or if made executable:
```bash
./gcp_project_manager.py <command> [options]
```

### Interactive Menu Options

When you run the tool without any commands, you'll see a menu with these options:

1. **List Projects** - Browse and filter projects
2. **View Project Details** - Get detailed information about a project
3. **Create New Project** - Create a new GCP project with guided prompts
4. **Update Project** - Update project name and labels
5. **Delete Project** - Delete a project with confirmation
6. **Restore Deleted Project** - Restore projects scheduled for deletion
7. **Check Projects Scheduled for Deletion** - View all projects marked for deletion
8. **View Project Usage & Services** - See usage statistics and active services
9. **Exit** - Quit the application

### Commands (Command-Line Mode)

#### List Projects

List all projects with optional filtering:

```bash
# List all projects
python gcp_project_manager.py list

# List active projects in organization
python gcp_project_manager.py list --org-id 123456789 --state ACTIVE

# List projects with specific label
python gcp_project_manager.py list --label env=production

# List projects created after a date
python gcp_project_manager.py list --created-after 2024-01-01

# Search projects by name/ID
python gcp_project_manager.py list --search "my-project"

# Output as JSON
python gcp_project_manager.py list --format json

# Output as CSV
python gcp_project_manager.py list --format csv
```

**Options:**
- `--org-id`: Organization ID to filter projects
- `--state`: Filter by lifecycle state (ACTIVE, DELETE_REQUESTED, DELETE_IN_PROGRESS)
- `--label`: Filter by labels (format: key=value,key2=value2)
- `--created-after`: Filter projects created after date (YYYY-MM-DD)
- `--created-before`: Filter projects created before date (YYYY-MM-DD)
- `--search`: Search term to match against project ID and name
- `--format`: Output format (table, json, csv) - default: table
- `--columns`: Comma-separated list of columns to display (for table/csv)

#### Create Project

Create a new GCP project:

```bash
# Create project with confirmation prompt
python gcp_project_manager.py create --project-id my-project --name "My Project"

# Create project in organization
python gcp_project_manager.py create --project-id my-project --name "My Project" --org-id 123456789

# Create project with labels
python gcp_project_manager.py create --project-id my-project --name "My Project" --label env=prod,team=backend

# Create project without confirmation
python gcp_project_manager.py create --project-id my-project --name "My Project" --confirm
```

**Options:**
- `--project-id`: Project ID (required, must be unique)
- `--name`: Project name (required)
- `--org-id`: Organization ID (parent)
- `--folder-id`: Folder ID (parent, takes precedence over org-id)
- `--label`: Labels (format: key=value,key2=value2)
- `--confirm`: Skip confirmation prompt

#### Update Project

Update project metadata:

```bash
# Update project name
python gcp_project_manager.py update --project-id my-project --name "New Name"

# Update project labels
python gcp_project_manager.py update --project-id my-project --label team=frontend,env=dev

# Update both name and labels
python gcp_project_manager.py update --project-id my-project --name "New Name" --label env=prod
```

**Options:**
- `--project-id`: Project ID to update (required)
- `--name`: New project name
- `--label`: Labels to update (format: key=value,key2=value2)
- `--confirm`: Skip confirmation prompt

#### Delete Project

Delete a GCP project:

```bash
# Delete with confirmation prompt
python gcp_project_manager.py delete --project-id my-project

# Delete without confirmation
python gcp_project_manager.py delete --project-id my-project --confirm

# Dry run (show what would be deleted)
python gcp_project_manager.py delete --project-id my-project --dry-run
```

**Options:**
- `--project-id`: Project ID to delete (required)
- `--confirm`: Skip confirmation prompt
- `--dry-run`: Show what would be deleted without actually deleting

#### Restore Project

Restore a deleted project:

```bash
# List projects that can be restored
python gcp_project_manager.py restore --list

# Restore specific project
python gcp_project_manager.py restore --project-id my-project

# List restorable projects in organization
python gcp_project_manager.py restore --list --org-id 123456789
```

**Options:**
- `--project-id`: Project ID to restore
- `--list`: List projects that can be restored
- `--org-id`: Organization ID (for listing restorable projects)
- `--format`: Output format when listing (table, json, csv) - default: table
- `--confirm`: Skip confirmation prompt

#### Check Deletion

Check projects scheduled for deletion:

```bash
# Check all projects scheduled for deletion
python gcp_project_manager.py check-deletion

# Check in specific organization
python gcp_project_manager.py check-deletion --org-id 123456789

# Output as JSON
python gcp_project_manager.py check-deletion --format json
```

**Options:**
- `--org-id`: Organization ID to check projects
- `--format`: Output format (table, json, csv) - default: table

#### Project Info

Get detailed information about a project:

```bash
# Get project info (table format)
python gcp_project_manager.py info --project-id my-project

# Get project info (JSON format)
python gcp_project_manager.py info --project-id my-project --format json
```

**Options:**
- `--project-id`: Project ID (required)
- `--format`: Output format (table, json) - default: table

#### Project Usage

Get project usage statistics and resource information:

```bash
# Get usage summary for a project
python gcp_project_manager.py usage --project-id my-project

# Get usage for all projects in organization
python gcp_project_manager.py usage --org-id 123456789

# Show only billing information
python gcp_project_manager.py usage --project-id my-project --billing

# Show only compute instances
python gcp_project_manager.py usage --project-id my-project --compute

# Show only storage buckets
python gcp_project_manager.py usage --project-id my-project --storage

# Show only enabled services
python gcp_project_manager.py usage --project-id my-project --services

# Show only actively used services (services with resources)
python gcp_project_manager.py usage --project-id my-project --active-services

# Show only resource quotas
python gcp_project_manager.py usage --project-id my-project --quotas

# Output as JSON
python gcp_project_manager.py usage --project-id my-project --format json
```

**Options:**
- `--project-id`: Project ID (required if --org-id not specified)
- `--org-id`: Organization ID to check usage for all projects
- `--billing`: Show billing information only
- `--compute`: Show compute instances only
- `--storage`: Show storage buckets only
- `--services`: Show enabled services/APIs only
- `--active-services`: Show actively used services (services with resources) only
- `--quotas`: Show resource quotas only
- `--summary`: Show usage summary (default: true)
- `--format`: Output format (table, json) - default: table

**Usage Information Includes:**
- Billing account status and details
- Compute instances count and details
- Storage buckets count and details
- Enabled services/APIs count and list
- **Actively used services** - Services that have actual resources (Compute Engine, Cloud Storage, Cloud SQL, Cloud Functions, Cloud Run, BigQuery, Pub/Sub, Firestore, GKE, etc.)
- Resource quotas and limits

**Active Services Detection:**
The tool automatically detects which GCP services are actively being used by checking for resources:
- **Compute Engine**: VM instances
- **Cloud Storage**: Storage buckets
- **Cloud SQL**: Database instances
- **Cloud Functions**: Functions (Gen2)
- **Cloud Run**: Services
- **BigQuery**: Datasets
- **Cloud Pub/Sub**: Topics
- **Cloud Firestore**: Databases
- **Kubernetes Engine**: GKE clusters

## Examples

### Example 1: List all production projects

```bash
python gcp_project_manager.py list --label env=production --state ACTIVE
```

### Example 2: Create a new project with labels

```bash
python gcp_project_manager.py create \
  --project-id my-new-project \
  --name "My New Project" \
  --org-id 123456789 \
  --label env=dev,team=backend
```

### Example 3: Find and restore deleted projects

```bash
# First, list projects scheduled for deletion
python gcp_project_manager.py restore --list

# Then restore a specific project
python gcp_project_manager.py restore --project-id my-deleted-project
```

### Example 4: Bulk operations with JSON output

```bash
# Get all projects as JSON for scripting
python gcp_project_manager.py list --format json > projects.json

# Filter and export to CSV
python gcp_project_manager.py list --state ACTIVE --format csv > active_projects.csv
```

### Example 5: Check project usage

```bash
# Get comprehensive usage summary for a project
python gcp_project_manager.py usage --project-id my-project

# Check usage for all projects in organization
python gcp_project_manager.py usage --org-id 123456789 --format json > usage_report.json

# Check which projects have compute instances
python gcp_project_manager.py usage --org-id 123456789 --compute

# Find which services are actively being used in a project
python gcp_project_manager.py usage --project-id my-project --active-services

# Compare enabled vs actively used services
python gcp_project_manager.py usage --project-id my-project --services --active-services
```

## Filtering

### By Lifecycle State

Filter projects by their lifecycle state:
- `ACTIVE`: Active projects
- `DELETE_REQUESTED`: Projects scheduled for deletion
- `DELETE_IN_PROGRESS`: Projects currently being deleted

### By Labels

Filter by labels using key-value pairs:
```bash
--label env=production,team=backend
```

### By Date Range

Filter projects created within a date range:
```bash
--created-after 2024-01-01 --created-before 2024-12-31
```

### By Search Term

Search in project ID and name:
```bash
--search "my-project"
```

### Combining Filters

Multiple filters can be combined:
```bash
python gcp_project_manager.py list \
  --org-id 123456789 \
  --state ACTIVE \
  --label env=production \
  --created-after 2024-01-01
```

## Output Formats

### Table Format (Default)

Human-readable table format suitable for terminal viewing.

### JSON Format

Machine-readable JSON format suitable for scripting and automation:
```bash
python gcp_project_manager.py list --format json
```

### CSV Format

Comma-separated values format suitable for spreadsheet import:
```bash
python gcp_project_manager.py list --format csv > projects.csv
```

## Error Handling

The tool provides clear error messages for common issues:

- **gcloud not installed**: Prompts to install Google Cloud SDK
- **Not authenticated**: Prompts to run `gcloud auth login`
- **Invalid project ID**: Validates project ID format
- **Project not found**: Clear error message when project doesn't exist
- **Permission errors**: Shows gcloud error messages

## Exit Codes

- `0`: Success
- `1`: Error (invalid input, gcloud error, etc.)
- `130`: Operation cancelled by user (Ctrl+C)

## Troubleshooting

### "gcloud CLI is not installed"

Install Google Cloud SDK from: https://cloud.google.com/sdk/docs/install

### "Not authenticated with gcloud"

Run:
```bash
gcloud auth login
```

### "Permission denied" errors

Ensure your account has the necessary permissions:
- `resourcemanager.projects.list`
- `resourcemanager.projects.create`
- `resourcemanager.projects.update`
- `resourcemanager.projects.delete`
- `resourcemanager.projects.undelete`

### Organization-level operations not working

Ensure you have organization-level permissions and the organization ID is correct.

## License

This tool is provided as-is for managing GCP projects.

## Contributing

Contributions are welcome! Please ensure all commands work correctly and include appropriate error handling.

