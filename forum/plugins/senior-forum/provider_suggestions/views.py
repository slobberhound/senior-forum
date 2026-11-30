from django.http import Http404, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from misago.threads.models import Thread
from misago.threads.permissions import exclude_invisible_threads
from misago.threads.viewmodels import ThreadsRootCategory

from .suggestions import get_suggestions


def get_visible_thread(request, thread_id):
    """Return the thread only if this user may see it, otherwise raise Http404."""
    root = ThreadsRootCategory(request)
    categories = [root.unwrap()] + root.subcategories
    visible = exclude_invisible_threads(request.user_acl, categories, Thread.objects)
    thread = visible.select_related("category").filter(pk=thread_id).first()
    if thread is None:
        raise Http404()
    return thread

@never_cache
@require_GET
def thread_resources(request, thread_id):
    thread = get_visible_thread(request, thread_id)
    items = get_suggestions(thread)
    return JsonResponse(
        {"suggestions": items, "is_sample": any(i.get("is_sample") for i in items)}
    )
