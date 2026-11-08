from django.http import Http404, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from misago.threads.models import Thread

from .suggestions import get_suggestions


def get_visible_thread(request, thread_id):
    """Return the thread only if this user may see it, otherwise raise Http404.

    TODO before serving real data: use the same permission check as
    geolocate/views.py. rigth now the response is fixed sample data only.
    """
    try:
        return Thread.objects.select_related("category").get(pk=thread_id)
    except Thread.DoesNotExist:
        raise Http404()


@never_cache
@require_GET
def thread_resources(request, thread_id):
    thread = get_visible_thread(request, thread_id)
    items = get_suggestions(thread)
    return JsonResponse(
        {"suggestions": items, "is_sample": any(i.get("is_sample") for i in items)}
    )
