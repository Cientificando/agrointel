from django import forms
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext_lazy

from apps.advisory.application import services
from apps.advisory.models import Conversation
from apps.core.domain.errors import DomainError
from apps.core.interfaces.web.decorators import add_domain_error, profile_required
from apps.core.interfaces.web.navigation import FARMER


class AskForm(forms.Form):
    question = forms.CharField(
        label=gettext_lazy("A sua pergunta"), max_length=1000, widget=forms.Textarea(attrs={"rows": 3})
    )


@profile_required(FARMER, "assistente")
def assistant(request, pk=None):
    """Assistente agronómico (PRD-13): respostas só com fontes validadas e citadas."""
    conversation = get_object_or_404(Conversation, pk=pk, user=request.user) if pk else None
    form = AskForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            reply = services.ask(user=request.user, question=form.cleaned_data["question"], conversation=conversation)
        except DomainError as exc:
            add_domain_error(form, exc)
        else:
            conversation, form = reply.conversation, AskForm()
    context = {
        "conversation": conversation,
        "chat": conversation.messages.all() if conversation else [],
        "conversations": Conversation.objects.filter(user=request.user)[:20],
        "form": form,
    }
    template = "advisory/_chat.html" if request.headers.get("HX-Request") else "advisory/assistant.html"
    return render(request, template, context)
