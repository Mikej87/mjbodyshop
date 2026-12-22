from .models import PopNote


def pop_notes(request):
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {"unread_pop_notes": 0}
    unread = PopNote.objects.exclude(seen_by=request.user).count()
    return {"unread_pop_notes": unread}
