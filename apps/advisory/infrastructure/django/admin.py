from django.contrib import admin, messages
from django.utils import timezone

from .models import Conversation, KnowledgeChunk, KnowledgeDocument, Message


class ChunkInline(admin.TabularInline):
    model = KnowledgeChunk
    extra = 0
    fields = ("position", "text")
    readonly_fields = ("position",)


@admin.register(KnowledgeDocument)
class KnowledgeDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "source", "status", "validated_by", "validated_on")
    list_filter = ("status",)
    search_fields = ("title", "source")
    readonly_fields = ("content_hash", "original_filename")
    inlines = [ChunkInline]
    actions = ["mark_validated"]

    @admin.action(description="Marcar como validado (exige 'validado por')")
    def mark_validated(self, request, queryset):
        missing = queryset.filter(validated_by="")
        if missing.exists():
            self.message_user(request, "Preencha 'validado por' antes de validar.", messages.ERROR)
            return
        queryset.update(status="validated", validated_on=timezone.localdate())


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ("role", "content", "citations", "refused", "created_at")


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "updated_at")
    inlines = [MessageInline]
