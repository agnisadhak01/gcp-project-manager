"""Output formatting utilities for GCP Project Manager CLI."""

import json
import csv
import io
from typing import List, Dict, Optional, Tuple
from tabulate import tabulate


def truncate_value(value: str, max_length: int = 40) -> str:
    """
    Truncate a string value to max_length with ellipsis.
    
    Args:
        value: String to truncate
        max_length: Maximum length
        
    Returns:
        Truncated string
    """
    if not value:
        return ''
    if len(str(value)) <= max_length:
        return str(value)
    return str(value)[:max_length - 3] + '...'


def format_table(projects: List[Dict], columns: Optional[List[str]] = None, numbered: bool = False) -> str:
    """
    Format projects as a table.
    
    Args:
        projects: List of project dictionaries
        columns: List of column names to include. If None, uses default columns.
        numbered: Whether to add row numbers
        
    Returns:
        Formatted table string
    """
    if not projects:
        return "No projects found."
    
    default_columns = ['projectId', 'name', 'owner', 'lifecycleState', 'createTime']
    columns = columns or default_columns
    
    # Build table data
    table_data = []
    for idx, project in enumerate(projects, 1):
        row = []
        
        # Add row number if requested
        if numbered:
            row.append(idx)
        
        for col in columns:
            value = project.get(col, '')
            
            # Format dates for readability (shorter format)
            if col == 'createTime' and value:
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
                    value = dt.strftime('%Y-%m-%d')
                except (ValueError, AttributeError):
                    pass
            
            # Truncate long values
            if col == 'projectId' and value:
                value = truncate_value(str(value), 30)
            elif col == 'name' and value:
                value = truncate_value(str(value), 40)
            elif col == 'owner' and value:
                value = truncate_value(str(value), 40)
            elif col == 'owner' and not value:
                value = ''
            
            # Format labels if present
            if col == 'labels' and isinstance(value, dict):
                label_pairs = [f"{k}={v}" for k, v in value.items()]
                value = ', '.join(label_pairs) if label_pairs else ''
            
            row.append(value)
        table_data.append(row)
    
    # Format column headers
    headers = []
    if numbered:
        headers.append('#')
    headers.extend([col.replace('_', ' ').title() for col in columns])
    
    # Use 'simple' format for cleaner look
    return tabulate(table_data, headers=headers, tablefmt='simple')


def format_json(projects: List[Dict], indent: int = 2) -> str:
    """
    Format projects as JSON.
    
    Args:
        projects: List of project dictionaries
        indent: JSON indentation level
        
    Returns:
        JSON string
    """
    return json.dumps(projects, indent=indent, default=str)


def format_csv(projects: List[Dict], columns: Optional[List[str]] = None) -> str:
    """
    Format projects as CSV.
    
    Args:
        projects: List of project dictionaries
        columns: List of column names to include. If None, uses default columns.
        
    Returns:
        CSV string
    """
    if not projects:
        return ""
    
    default_columns = ['projectId', 'name', 'projectNumber', 'owner', 'lifecycleState', 'createTime']
    columns = columns or default_columns
    
    # Build CSV rows
    rows = []
    for project in projects:
        row = {}
        for col in columns:
            value = project.get(col, '')
            
            # Format labels if present
            if col == 'labels' and isinstance(value, dict):
                label_pairs = [f"{k}={v}" for k, v in value.items()]
                value = ', '.join(label_pairs) if label_pairs else ''
            
            row[col] = value
        rows.append(row)
    
    # Convert to CSV string using csv module for proper escaping
    import io
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def paginate_projects(projects: List[Dict], page: int = 1, per_page: int = 20) -> Tuple[List[Dict], int, int]:
    """
    Paginate a list of projects.
    
    Args:
        projects: List of project dictionaries
        page: Current page number (1-indexed)
        per_page: Number of items per page
        
    Returns:
        Tuple of (paginated_projects, total_pages, current_page)
    """
    if not projects:
        return [], 0, 0
    
    total_pages = (len(projects) + per_page - 1) // per_page
    
    if page < 1:
        page = 1
    elif page > total_pages:
        page = total_pages
    
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    
    paginated = projects[start_idx:end_idx]
    
    return paginated, total_pages, page


def sort_projects(projects: List[Dict], sort_by: str = 'date', reverse: bool = True) -> List[Dict]:
    """
    Sort projects by specified field.
    
    Args:
        projects: List of project dictionaries
        sort_by: Field to sort by ('date', 'name', 'id', 'state')
        reverse: Whether to sort in reverse order (default: True for newest first)
        
    Returns:
        Sorted list of projects
    """
    if not projects:
        return projects
    
    from datetime import datetime
    
    def get_sort_key(project: Dict) -> tuple:
        if sort_by == 'date':
            create_time = project.get('createTime', '')
            try:
                dt = datetime.fromisoformat(create_time.replace('Z', '+00:00'))
                return (dt,)
            except (ValueError, AttributeError):
                return (datetime.min,)
        elif sort_by == 'name':
            return (project.get('name', '').lower(),)
        elif sort_by == 'id':
            return (project.get('projectId', '').lower(),)
        elif sort_by == 'state':
            return (project.get('lifecycleState', '').upper(),)
        else:
            return (0,)
    
    try:
        sorted_projects = sorted(projects, key=get_sort_key, reverse=reverse)
        return sorted_projects
    except Exception:
        return projects


def format_output(
    projects: List[Dict],
    format_type: str = 'table',
    columns: Optional[List[str]] = None,
    numbered: bool = False
) -> str:
    """
    Format projects output based on format type.
    
    Args:
        projects: List of project dictionaries
        format_type: Output format ('table', 'json', 'csv')
        columns: List of column names to include (for table/csv)
        numbered: Whether to add row numbers (for table format)
        
    Returns:
        Formatted output string
    """
    format_type = format_type.lower()
    
    if format_type == 'json':
        return format_json(projects)
    elif format_type == 'csv':
        return format_csv(projects, columns)
    else:  # default to table
        return format_table(projects, columns, numbered=numbered)

