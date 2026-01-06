"""Filtering logic for GCP projects."""

from datetime import datetime
from typing import Optional


def filter_by_state(projects: list[dict], state: Optional[str]) -> list[dict]:
    """
    Filter projects by lifecycle state.
    
    Args:
        projects: List of project dictionaries
        state: Lifecycle state to filter by (ACTIVE, DELETE_REQUESTED, DELETE_IN_PROGRESS)
        
    Returns:
        Filtered list of projects
    """
    if not state:
        return projects
    
    state_upper = state.upper()
    return [p for p in projects if p.get('lifecycleState', '').upper() == state_upper]


def filter_by_labels(projects: list[dict], labels: Optional[dict]) -> list[dict]:
    """
    Filter projects by labels.
    
    Args:
        projects: List of project dictionaries
        labels: Dictionary of label key-value pairs to filter by
        
    Returns:
        Filtered list of projects
    """
    if not labels:
        return projects
    
    filtered = []
    for project in projects:
        project_labels = project.get('labels', {}) or {}
        
        # Check if all required labels match
        match = True
        for key, value in labels.items():
            if project_labels.get(key) != value:
                match = False
                break
        
        if match:
            filtered.append(project)
    
    return filtered


def filter_by_date_range(
    projects: list[dict],
    created_after: Optional[datetime],
    created_before: Optional[datetime]
) -> list[dict]:
    """
    Filter projects by creation date range.
    
    Args:
        projects: List of project dictionaries
        created_after: Filter projects created after this date
        created_before: Filter projects created before this date
        
    Returns:
        Filtered list of projects
    """
    if not created_after and not created_before:
        return projects
    
    filtered = []
    for project in projects:
        create_time = project.get('createTime')
        if not create_time:
            continue
        
        try:
            # Parse ISO 8601 format timestamp
            project_date = datetime.fromisoformat(create_time.replace('Z', '+00:00'))
            
            # Convert to naive datetime for comparison if needed
            if project_date.tzinfo:
                project_date = project_date.replace(tzinfo=None)
            
            if created_after and project_date < created_after:
                continue
            
            if created_before and project_date > created_before:
                continue
            
            filtered.append(project)
        except (ValueError, AttributeError):
            # Skip projects with invalid date formats
            continue
    
    return filtered


def filter_by_search(projects: list[dict], search_term: Optional[str]) -> list[dict]:
    """
    Filter projects by searching in project ID and name.
    
    Args:
        projects: List of project dictionaries
        search_term: Search term to match against project ID and name
        
    Returns:
        Filtered list of projects
    """
    if not search_term:
        return projects
    
    search_lower = search_term.lower()
    filtered = []
    
    for project in projects:
        project_id = project.get('projectId', '').lower()
        project_name = project.get('name', '').lower()
        
        if search_lower in project_id or search_lower in project_name:
            filtered.append(project)
    
    return filtered


def apply_filters(
    projects: list[dict],
    state: Optional[str] = None,
    labels: Optional[dict] = None,
    created_after: Optional[datetime] = None,
    created_before: Optional[datetime] = None,
    search: Optional[str] = None
) -> list[dict]:
    """
    Apply all filters to a list of projects.
    
    Args:
        projects: List of project dictionaries
        state: Lifecycle state filter
        labels: Labels filter
        created_after: Created after date filter
        created_before: Created before date filter
        search: Search term filter
        
    Returns:
        Filtered list of projects
    """
    filtered = projects
    
    filtered = filter_by_state(filtered, state)
    filtered = filter_by_labels(filtered, labels)
    filtered = filter_by_date_range(filtered, created_after, created_before)
    filtered = filter_by_search(filtered, search)
    
    return filtered

