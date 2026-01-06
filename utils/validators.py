"""Input validation utilities for GCP Project Manager CLI."""

import re
from datetime import datetime
from typing import Optional


def validate_project_id(project_id: str) -> tuple[bool, Optional[str]]:
    """
    Validate GCP project ID format.
    
    Args:
        project_id: Project ID to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not project_id:
        return False, "Project ID cannot be empty"
    
    if len(project_id) < 6:
        return False, "Project ID must be at least 6 characters"
    
    if len(project_id) > 30:
        return False, "Project ID must be at most 30 characters"
    
    # Project ID can contain lowercase letters, numbers, and hyphens
    # Must start with a lowercase letter
    pattern = r'^[a-z][a-z0-9-]*[a-z0-9]$'
    if not re.match(pattern, project_id):
        return False, (
            "Project ID must start with a lowercase letter, "
            "contain only lowercase letters, numbers, and hyphens, "
            "and end with a lowercase letter or number"
        )
    
    return True, None


def validate_organization_id(org_id: str) -> tuple[bool, Optional[str]]:
    """
    Validate GCP organization ID format.
    
    Args:
        org_id: Organization ID to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not org_id:
        return False, "Organization ID cannot be empty"
    
    # Organization ID is typically numeric
    if not org_id.isdigit():
        return False, "Organization ID must be numeric"
    
    if len(org_id) < 8:
        return False, "Organization ID appears to be invalid (too short)"
    
    return True, None


def validate_date(date_string: str) -> tuple[bool, Optional[str], Optional[datetime]]:
    """
    Validate date string in YYYY-MM-DD format.
    
    Args:
        date_string: Date string to validate
        
    Returns:
        Tuple of (is_valid, error_message, datetime_object)
    """
    if not date_string:
        return False, "Date cannot be empty", None
    
    try:
        date_obj = datetime.strptime(date_string, "%Y-%m-%d")
        return True, None, date_obj
    except ValueError:
        return False, f"Invalid date format. Expected YYYY-MM-DD, got: {date_string}", None


def validate_labels(labels_string: str) -> tuple[bool, Optional[str], Optional[dict]]:
    """
    Validate labels string format (key=value,key2=value2).
    
    Args:
        labels_string: Labels string to validate
        
    Returns:
        Tuple of (is_valid, error_message, labels_dict)
    """
    if not labels_string:
        return True, None, {}
    
    labels = {}
    try:
        for label_pair in labels_string.split(','):
            label_pair = label_pair.strip()
            if '=' not in label_pair:
                return False, f"Invalid label format: {label_pair}. Expected key=value", None
            
            key, value = label_pair.split('=', 1)
            key = key.strip()
            value = value.strip()
            
            if not key:
                return False, "Label key cannot be empty", None
            
            # Validate key format (lowercase letters, numbers, hyphens, underscores)
            if not re.match(r'^[a-z0-9_-]+$', key):
                return False, (
                    f"Invalid label key: {key}. "
                    "Keys must contain only lowercase letters, numbers, hyphens, and underscores"
                ), None
            
            # Validate value format
            if not re.match(r'^[a-z0-9_-]+$', value):
                return False, (
                    f"Invalid label value: {value}. "
                    "Values must contain only lowercase letters, numbers, hyphens, and underscores"
                ), None
            
            labels[key] = value
        
        return True, None, labels
    except Exception as e:
        return False, f"Error parsing labels: {str(e)}", None


def validate_lifecycle_state(state: str) -> tuple[bool, Optional[str]]:
    """
    Validate lifecycle state value.
    
    Args:
        state: Lifecycle state to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    valid_states = ['ACTIVE', 'DELETE_REQUESTED', 'DELETE_IN_PROGRESS']
    state_upper = state.upper()
    
    if state_upper not in valid_states:
        return False, f"Invalid lifecycle state: {state}. Valid states: {', '.join(valid_states)}"
    
    return True, None

