from django.http import JsonResponse
from core.decorators import require_permission

@require_permission('project', 'read')
def get_projects(request):
    return JsonResponse({
        'projects': [
            {'id': 1, 'name': 'Project Alpha'},
            {'id': 2, 'name': 'Project Beta'}
        ]
    })

@require_permission('project', 'create')
def create_project(request):
    return JsonResponse({'message': 'Project created', 'id': 999})

@require_permission('project', 'delete')
def delete_project(request, project_id):
    return JsonResponse({'message': f'Project {project_id} deleted'})