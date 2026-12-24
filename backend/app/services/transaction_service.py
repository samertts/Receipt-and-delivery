"""Transaction service — business logic for transaction CRUD and deep updates."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy import desc
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.exceptions import NotFoundError, ValidationError
from app.domain.chain_of_custody import SampleState, create_custody_event
from app.models.custody_event import CustodyEvent
from app.models.transaction import Transaction
from app.models.transaction_item import TransactionItem
from app.models.user import User
from app.repositories import TransactionRepository
from app.services.organization_access import organization_scope


class TransactionService:
    def __init__(self, db: Session, gula_client=None, tenant_id: str = "") -> None:
        self.db = db
        self.repo = TransactionRepository(db)
        self.gula_client = gula_client
        self.tenant_id = tenant_id

    def list_transactions(
        self,
        page: int = 1,
        limit: int = 20,
        status: str = "",
        search: str = "",
        current_user: User | None = None,
    ) -> tuple[list[Transaction], int]:
        allowed = organization_scope(self.db, current_user) if current_user is not None else None
        return self.repo.list_with_filters(
            page=page, limit=limit, status=status, search=search,
            institution_ids=allowed,
        )

    def _ensure_transaction_access(
        self, txn: Transaction, current_user: User | None
    ) -> None:
        if current_user is None:
            return
        allowed = organization_scope(self.db, current_user)
        if allowed is not None and not (
            str(txn.sender_organization_id) in allowed
            or str(txn.receiver_organization_id) in allowed
        ):
            # Use not-found semantics to avoid confirming cross-organization IDs.
            raise NotFoundError("المعاملة غير موجودة")

    def _ensure_payload_access(
        self, sender_id: str, receiver_id: str, current_user: User | None
    ) -> None:
        if current_user is None:
            return
        allowed = organization_scope(self.db, current_user)
        if allowed is not None and not (
            str(sender_id) in allowed or str(receiver_id) in allowed
        ):
            raise NotFoundError("المعاملة غير موجودة")

    def create_transaction(
        self,
        payload: dict[str, Any],
        request: Any = None,
        current_user: User | None = None,
    ) -> Transaction:
        items = payload.get("items", [])
        self._validate_item_counts(items)

        # Generate transaction number
        transaction_no = self._generate_transaction_no(payload["transaction_type"])

        # Create transaction object
        txn = Transaction(
            transaction_no=transaction_no,
            transaction_type=payload["transaction_type"],
            sender_organization_id=payload["sender_organization_id"],
            receiver_organization_id=payload["receiver_organization_id"],
            sender_name=payload["sender_name"],
            receiver_name=payload["receiver_name"],
            sender_job_title=payload.get("sender_job_title", ""),
            receiver_job_title=payload.get("receiver_job_title", ""),
            authorization_no=payload.get("authorization_no", ""),
            authorization_date=payload.get("authorization_date", ""),
            transaction_date=payload["transaction_date"],
            notes=payload.get("notes", ""),
            transport_info=payload.get("transport_info", ""),
            status=payload.get("status", "draft"),
            created_by=str(current_user.id) if current_user else "",
        )
        self._ensure_payload_access(
            txn.sender_organization_id, txn.receiver_organization_id, current_user
        )
        self.db.add(txn)
        self.db.flush()  # Get the ID without committing

        for item_data in items:
            item = TransactionItem(
                transaction_id=str(txn.id),
                sample_type=item_data.get(
                    "sample_type",
                    item_data.sample_type if hasattr(item_data, "sample_type") else "",
                ),
                total_count=item_data.get(
                    "total_count",
                    item_data.total_count if hasattr(item_data, "total_count") else 0,
                ),
                valid_count=item_data.get(
                    "valid_count",
                    item_data.valid_count if hasattr(item_data, "valid_count") else 0,
                ),
                damaged_count=item_data.get(
                    "damaged_count",
                    item_data.damaged_count
                    if hasattr(item_data, "damaged_count")
                    else 0,
                ),
                rejected_count=item_data.get(
                    "rejected_count",
                    item_data.rejected_count
                    if hasattr(item_data, "rejected_count")
                    else 0,
                ),
                nonconforming_count=item_data.get(
                    "nonconforming_count",
                    item_data.nonconforming_count
                    if hasattr(item_data, "nonconforming_count")
                    else 0,
                ),
                transport_condition=item_data.get(
                    "transport_condition",
                    item_data.transport_condition
                    if hasattr(item_data, "transport_condition")
                    else "",
                ),
                notes=item_data.get(
                    "notes", item_data.notes if hasattr(item_data, "notes") else ""
                ),
            )
            self.db.add(item)

        self.db.commit()
        self.db.refresh(txn)

        log_audit(
            user_id=str(current_user.id) if current_user else "system",
            action_type="transaction_created",
            request=request,
            details=f"إنشاء معاملة: {txn.transaction_no} ({payload['transaction_type']})",
            db=self.db,
            changes_json=json.dumps(
                {
                    "transaction_no": txn.transaction_no,
                    "type": payload["transaction_type"],
                }
            ),
        )
        return txn

    def get_transaction(
        self, txn_id: str, current_user: User | None = None
    ) -> Transaction:
        txn = self.repo.find_by_id_with_items(txn_id)
        if not txn:
            raise NotFoundError("المعاملة غير موجودة")
        self._ensure_transaction_access(txn, current_user)
        return txn

    def update_transaction(
        self,
        txn_id: str,
        update_data: dict[str, Any],
        request: Any = None,
        current_user: User | None = None,
    ) -> Transaction:
        txn = self.repo.find_by_id_with_items(txn_id)
        if not txn:
            raise NotFoundError("المعاملة غير موجودة")
        self._ensure_transaction_access(txn, current_user)

        items_data = update_data.pop("items", None)
        merged_items = None
        if items_data is not None:
            existing_by_id = {
                str(item.id): {
                    "id": str(item.id),
                    "sample_type": item.sample_type,
                    "total_count": item.total_count,
                    "valid_count": item.valid_count,
                    "damaged_count": item.damaged_count,
                    "rejected_count": item.rejected_count,
                    "nonconforming_count": item.nonconforming_count,
                    "transport_condition": item.transport_condition,
                    "notes": item.notes,
                }
                for item in txn.items
            }
            merged_by_id = dict(existing_by_id)
            new_items = []
            for item_data in items_data:
                item_id = str(item_data.get("id")) if item_data.get("id") else ""
                if item_id:
                    if item_id not in merged_by_id:
                        raise ValidationError("بند المعاملة غير موجود")
                    if item_data.get("delete"):
                        merged_by_id.pop(item_id)
                    else:
                        for key, value in item_data.items():
                            if key not in ("id", "delete") and value is not None:
                                merged_by_id[item_id][key] = value
                elif not item_data.get("delete"):
                    new_items.append(
                        {
                            "sample_type": item_data.get("sample_type", ""),
                            "total_count": item_data.get("total_count", 1),
                            "valid_count": item_data.get("valid_count", 0),
                            "damaged_count": item_data.get("damaged_count", 0),
                            "rejected_count": item_data.get("rejected_count", 0),
                            "nonconforming_count": item_data.get("nonconforming_count", 0),
                            "transport_condition": item_data.get("transport_condition", ""),
                            "notes": item_data.get("notes", ""),
                        }
                    )
            merged_items = list(merged_by_id.values()) + new_items
            self._validate_item_counts(merged_items)

        proposed_sender = update_data.get("sender_organization_id", txn.sender_organization_id)
        proposed_receiver = update_data.get("receiver_organization_id", txn.receiver_organization_id)
        self._ensure_payload_access(proposed_sender, proposed_receiver, current_user)

        changes = self._build_changes_dict(txn, update_data)

        for key, value in update_data.items():
            setattr(txn, key, value)

        if items_data is not None:
            existing_ids = {str(item.id) for item in txn.items}

            for item_data in items_data:
                item_id = item_data.get("id")
                item_id_key = str(item_id) if item_id else ""
                if item_id_key and item_id_key in existing_ids:
                    item = (
                        self.db.query(TransactionItem)
                        .filter(TransactionItem.id == item_id)
                        .first()
                    )
                    if item:
                        if item_data.get("delete"):
                            self.db.delete(item)
                            changes.setdefault("items_deleted", []).append(item_id)
                        else:
                            for k, v in item_data.items():
                                if k not in ("id", "delete") and v is not None:
                                    setattr(item, k, v)
                            changes.setdefault("items_updated", []).append(item_id)
                elif not item_id and not item_data.get("delete"):
                    item = TransactionItem(
                        transaction_id=str(txn.id),
                        sample_type=item_data.get("sample_type", ""),
                        total_count=item_data.get("total_count", 1),
                        valid_count=item_data.get("valid_count", 0),
                        damaged_count=item_data.get("damaged_count", 0),
                        rejected_count=item_data.get("rejected_count", 0),
                        nonconforming_count=item_data.get("nonconforming_count", 0),
                        transport_condition=item_data.get("transport_condition", ""),
                        notes=item_data.get("notes", ""),
                    )
                    self.db.add(item)
                    changes.setdefault("items_added", []).append(1)

        self.db.commit()
        self.db.refresh(txn, ["items"])

        log_audit(
            user_id=str(current_user.id) if current_user else "system",
            action_type="transaction_updated",
            request=request,
            details=f"تحديث معاملة: {txn.transaction_no}",
            db=self.db,
            changes_json=json.dumps(changes) if changes else "",
        )
        return txn

    def transition_custody(
        self,
        txn_id: str,
        payload: dict[str, Any],
        request: Any = None,
        current_user: User | None = None,
    ) -> CustodyEvent:
        txn = self.repo.get(txn_id)
        if not txn:
            raise NotFoundError("المعاملة غير موجودة")
        self._ensure_transaction_access(txn, current_user)

        try:
            current = SampleState(payload["current_state"])
            target = SampleState(payload["target_state"])
        except (KeyError, ValueError) as exc:
            raise ValidationError("حالة العينة غير معروفة") from exc

        idempotency_key = payload["idempotency_key"]
        existing = (
            self.db.query(CustodyEvent)
            .filter(CustodyEvent.idempotency_key == idempotency_key)
            .first()
        )
        if existing:
            if str(existing.transaction_id) != str(txn.id):
                raise ValidationError("مفتاح idempotency مستخدم لمعاملة أخرى")
            return existing

        latest = (
            self.db.query(CustodyEvent)
            .filter(CustodyEvent.sample_id == payload["sample_id"])
            .order_by(desc(CustodyEvent.occurred_at), desc(CustodyEvent.created_at))
            .first()
        )
        if latest and latest.to_state != current.value:
            raise ValidationError(
                f"تعارض في نسخة حالة العينة: الحالة الحالية هي {latest.to_state}"
            )

        event_data = create_custody_event(
            sample_id=payload["sample_id"],
            actor_id=str(current_user.id) if current_user else "system",
            current=current,
            target=target,
            idempotency_key=idempotency_key,
            reason=payload.get("reason", ""),
            occurred_at=payload.get("occurred_at"),
        )
        event = CustodyEvent(
            sample_id=event_data.sample_id,
            transaction_id=str(txn.id),
            actor_id=event_data.actor_id,
            from_state=event_data.from_state.value,
            to_state=event_data.to_state.value,
            occurred_at=event_data.occurred_at,
            idempotency_key=event_data.idempotency_key,
            reason=event_data.reason,
        )
        self.db.add(event)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            winner = (
                self.db.query(CustodyEvent)
                .filter(CustodyEvent.idempotency_key == idempotency_key)
                .first()
            )
            if winner and str(winner.transaction_id) == str(txn.id):
                return winner
            raise ValidationError("مفتاح idempotency مستخدم لمعاملة أخرى") from exc
        self.db.refresh(event)
        if self.gula_client and self.tenant_id:
            delivery = self.gula_client.publish_custody_transition(
                sample_id=event.sample_id,
                transaction_id=str(txn.id),
                actor_id=event.actor_id,
                from_state=event.from_state,
                to_state=event.to_state,
                idempotency_key=event.idempotency_key,
                occurred_at=event.occurred_at,
                tenant_id=self.tenant_id,
                reason=event.reason,
            )
            if delivery.get("status") == "failed":
                # The local custody record remains authoritative for this service;
                # retry/reconciliation can safely replay the same idempotency key.
                import logging
                logging.getLogger("receipt.gula").error(
                    "GULA custody event delivery failed sample_id=%s", event.sample_id
                )

        log_audit(
            user_id=str(current_user.id) if current_user else "system",
            action_type="sample_custody_transition",
            request=request,
            details=f"انتقال عينة {event.sample_id}: {event.from_state} -> {event.to_state}",
            db=self.db,
            changes_json=json.dumps(
                {
                    "sample_id": event.sample_id,
                    "from_state": event.from_state,
                    "to_state": event.to_state,
                    "idempotency_key": event.idempotency_key,
                }
            ),
        )
        return event

    def delete_transaction(
        self,
        txn_id: str,
        request: Any = None,
        current_user: User | None = None,
    ) -> None:
        txn = self.repo.get(txn_id)
        if not txn:
            raise NotFoundError("المعاملة غير موجودة")
        self._ensure_transaction_access(txn, current_user)
        self.repo.delete(txn_id)

        log_audit(
            user_id=str(current_user.id) if current_user else "system",
            action_type="transaction_deleted",
            request=request,
            details=f"حذف معاملة: {txn.transaction_no}",
            db=self.db,
            changes_json=json.dumps({"transaction_no": txn.transaction_no}),
        )

    @staticmethod
    def _generate_transaction_no(txn_type: str) -> str:
        import uuid

        short_id = uuid.uuid4().hex[:8].upper()
        return (
            f"TXN-{txn_type[:3].upper()}-{datetime.now().strftime('%Y%m%d')}-{short_id}"
        )

    @staticmethod
    def _validate_item_counts(items: list) -> None:
        for i, item in enumerate(items):
            if hasattr(item, "valid_count"):
                valid = item.valid_count
                damaged = item.damaged_count
                rejected = item.rejected_count
                nonconf = item.nonconforming_count
                total = item.total_count
            else:
                valid = item.get("valid_count", 0)
                damaged = item.get("damaged_count", 0)
                rejected = item.get("rejected_count", 0)
                nonconf = item.get("nonconforming_count", 0)
                total = item.get("total_count", 0)
            total_sub = valid + damaged + rejected + nonconf
            if total != total_sub:
                raise ValidationError(
                    f"مجاميع العينة غير متطابقة في البند {i + 1}: "
                    f"المجموع ({total}) != "
                    f"صالح ({valid}) + تالف ({damaged}) + "
                    f"مرفوض ({rejected}) + غير مطابق ({nonconf})",
                )

    @staticmethod
    def _build_changes_dict(txn: Transaction, update_data: dict) -> dict:
        changes = {}
        for key, value in update_data.items():
            old = getattr(txn, key, None)
            if old != value:
                changes[key] = {
                    "old": str(old) if old else "",
                    "new": str(value) if value else "",
                }
        return changes
