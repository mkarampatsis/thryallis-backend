import json

from flask import Blueprint, Response, request, jsonify
from flask import current_app
from src.models.mitos.mitos import Mitos
from bson import json_util
from mongoengine.queryset.visitor import Q

mitos = Blueprint("mitos", __name__)

GRID_FIELDS = {
    "service_id": "service_id",
    "official_title": "metadata.process.official_title",
    "description": "metadata.process.description",
    "application_type": "metadata.process.application_type",
    "sync_status": "sync_status",
    "org_owner_name": "metadata.process.org_owner.title.el",
    "provision_org_owner_name": ("metadata.process.provision_org_directory"),
}

OUTPUT_FIELDS = (
    "service_id",
    "metadata.process.official_title",
    "metadata.process.description",
    "metadata.process.alternative_titles",
    "metadata.process.org_owner",
    "metadata.process.provision_org_directory",
    "metadata.process.application_type",
    "metadata.process.application_submission_type",
    "sync_status",
)


def get_path(document, path, default=None):
    """Read a dotted path from nested dicts, including arrays of dicts."""
    value = document

    for part in path.split("."):
        if isinstance(value, list):
            value = [item.get(part) for item in value if isinstance(item, dict)]
        elif isinstance(value, dict):
            value = value.get(part)
        else:
            return default

    return value if value is not None else default


def to_api_row(document):
    process = get_path(document, "metadata.process", {}) or {}
    org_owner = process.get("org_owner") or {}

    # Convert the source title.el shape to the API's name shape.
    org_owner_result = None
    if org_owner:
        org_owner_result = {
            "id": org_owner.get("id"),
            "name": get_path(org_owner, "title.el"),
        }

    # provision_org_owners = []
    # for owner in process.get("provision_org_directory") or []:
    #     print(f"Processing provision_org_directory owner: {owner}")  # Debugging line
    #     provision_org_owners.append(
    #         {
    #             owner.get("id"),
    #             "name": get_path(owner, "title.el"),
    #         }
    #     )

    return {
        "org_owner": org_owner_result,
        # "provision_org_directory": provision_org_owners,
        "provision_org_directory": process.get("provision_org_directory", []),
        "service_id": document.get("service_id"),
        "description": process.get("description"),
        "official_title": process.get("official_title"),
        "alternative_titles": process.get("alternative_titles", []),
        "application_type": process.get("application_type"),
        "application_submission_type": (process.get("application_submission_type", [])),
        "sync_status": document.get("sync_status"),
    }


@mitos.route("/all/pagination", methods=["GET"])
def get_all_mitos_with_pagination():
    try:
        page = max(int(request.args.get("page", 1)), 1)
        page_size = min(max(int(request.args.get("pageSize", 100)), 1), 500)

        # AG Grid may send `filter` or `filterModel`, depending on your setup.
        filter_data = json.loads(
            request.args.get("filterModel") or request.args.get("filter") or "{}"
        )

        query = Q()

        # This handles simple text filters shaped like:
        # {"official_title": {"filter": "tax"}}
        # and AG Grid's text filter shape:
        # {"official_title": {"filterType":"text","type":"contains","filter":"tax"}}
        for grid_col, condition in filter_data.items():
            db_field = GRID_FIELDS.get(grid_col)
            if not db_field or not isinstance(condition, dict):
                continue

            value = condition.get("filter")
            if value is None or value == "":
                continue

            query &= Q(**{f"{db_field}__icontains": value})

        # AG Grid sends sortModel as a JSON array, e.g.
        # [{"colId":"official_title","sort":"asc"}]
        sort_model = json.loads(request.args.get("sortModel", "[]"))
        order_by = []

        for sort in sort_model:
            grid_col = sort.get("colId")
            direction = sort.get("sort")
            db_field = GRID_FIELDS.get(grid_col)

            if db_field and direction in ("asc", "desc"):
                order_by.append(f"-{db_field}" if direction == "desc" else db_field)

        # A deterministic sort helps pagination when the selected sort values
        # are the same. Add only if this field is indexed in the Cosmos policy.
        queryset = Mitos.objects(query).only(*OUTPUT_FIELDS)

        print(f"Queryset count: {queryset.count()}")  # Debugging line

        if order_by:
            queryset = queryset.order_by(*order_by)

        queryset = queryset.skip((page - 1) * page_size).limit(page_size)

        rows = [to_api_row(doc.to_mongo().to_dict()) for doc in queryset]

        total = Mitos.objects(query).count()

        queryset = Mitos.objects(query)
        queryset = queryset.only(*OUTPUT_FIELDS)

        rows = [
            to_api_row(doc.to_mongo().to_dict())
            for doc in queryset.order_by(*order_by)
            .skip((page - 1) * page_size)
            .limit(page_size)
        ]

        return jsonify({"rows": rows, "total": total}), 200

    except (ValueError, json.JSONDecodeError) as exc:
        return jsonify(
            {"error": f"Invalid pagination/filter/sort parameter: {exc}"}
        ), 400
    except Exception as exc:
        # Log the exception server-side; return an appropriate server error.
        current_app.logger.exception("Failed to fetch paginated Mitos")
        return jsonify({"error": "Failed to fetch services"}), 500
