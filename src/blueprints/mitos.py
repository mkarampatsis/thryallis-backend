import json

from flask import Blueprint, Response, request

from src.blueprints.utils import convert_greek_accented_chars
from src.models.sdad.dictionary import Dictionary
from src.models.mitos.mitos import Mitos

from bson import json_util

mitos = Blueprint("mitos", __name__)

# Mitos Routes
@mitos.route("/all/pagination")
def get_all_mitos_with_pagination():
  try:
    # Pagination
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("pageSize", 100))

    # Filtering
    filters = json.loads(request.args.get("filter", "{}"))
    # print("FIlters>>",filters)
    query = {}
    
    for field, condition in filters.items():
      field = field.split(".")[0] + "__" + field.split(".")[1] if field in ["organizationCode.preferredLabel", "subOrganizationOf.preferredLabel"] else field
      value = condition.get("filter")
      if value:
          # Use icontains for text fields
          query[f"{field}__icontains"] = value   
    # print("Constructed Query>>", query)
    # Sorting
    sort_model = json.loads(request.args.get("sortModel", "[]"))
    order_by_list = []
    for sort in sort_model:
      col = sort.get("colId")
      order = sort.get("sort")
      if col and order:
          order_by_list.append(f"{'' if order == 'asc' else '-'}{col}")
    total = Mitos.objects(**query).count()
    # print("Total Count>>", total)
    # print("Query>>",**query)
    # print("order_by_list>>",order_by_list)
    # print("Pages>>",page, page_size)

    orgs  = (
      Mitos.objects(**query)
        .order_by(*order_by_list)
        .skip((page - 1) * page_size)
        .limit(page_size)
        .order_by("preferredLabel")
    )

    data = [u.to_mongo().to_dict() for u in orgs]

    return json.loads(json_util.dumps({"rows": data, "total": total})), 200
  except Exception as e:
    print("Error:", e)
    return Response(
      json.dumps({"error": f"Δεν βρέθηκαν στοιχεία για τους φορείς {e}"}),
      mimetype="application/json",
      status=404,
    )