from datetime import datetime

import niquests
import pytz


class WSGateway:
    def __init__(self, url, token):
        self.session = niquests.Session()
        self.url = url
        self.session.headers = {
            "Authorization": f"Bearer {token.strip()}",
        }

    TYPE_MAP = {
        "WITHDRAWAL:E_TRANSFER": "eTransferName",
        "INTERNAL_TRANSFER:SOURCE": "type",
        "DEPOSIT:AFT": "aftOriginatorName",
        "WITHDRAWAL:AFT": "aftOriginatorName",
        "WITHDRAWAL:BILL_PAY": "billPayCompanyName",
        "CREDIT_CARD_PAYMENT:None": "type",
        "REIMBURSEMENT:CASHBACK": "subType",
        "INTEREST:None": "type",
        "DEBIT:EFT": "subType",
        "CREDIT_CARD:PURCHASE": "spendMerchant",
        "CREDIT_CARD:REFUND": "spendMerchant",
        "CREDIT_CARD:PAYMENT": "spendMerchant",
        "CREDIT_CARD:INTEREST": "spendMerchant",
    }

    def parse_activity_data(self, response_data):
        activities = []
        edges = response_data["data"]["activityFeedItems"]["edges"]
        for node in edges:
            activity = node["node"]
            amount = float(activity["amount"])
            amount_sign = activity["amountSign"]
            # Input datetime string
            # Parse the input datetime string into a datetime object
            utc_datetime = datetime.fromisoformat(activity["occurredAt"])
            est_timezone = pytz.timezone("America/Toronto")
            est_datetime = utc_datetime.astimezone(est_timezone)
            date = est_datetime.strftime("%Y-%m-%d")

            activity_type = activity["type"]
            description = (
                activity[self.TYPE_MAP[f"{activity_type}:{activity['subType']}"]]
                if not activity_type == "INTEREST"
                else "CASH-INTEREST",
            )

            try:
                activity_data = {
                    "date": date,
                    "transaction": activity["type"],
                    "description": description,
                    "amount": amount * (-1 if amount_sign == "negative" else 1),
                    "balance": 0,
                }
            except KeyError as e:
                print(activity)
                print(e)
                continue

            activities.append(activity_data)
        return activities

    def get_next_page_cursor(self, response_data):
        page_info = response_data["data"]["activityFeedItems"]["pageInfo"]
        if page_info.get("hasNextPage"):
            return page_info["endCursor"]
        else:
            return None

    def _get_data(self, account_ids, start_date, end_date, cursor=None):
        payload = {
            "operationName": "FetchActivityFeedItems",
            "variables": {
                "orderBy": "OCCURRED_AT_DESC",
                "condition": {
                    "accountIds": account_ids,
                    "startDate": start_date,
                    "endDate": end_date,
                },
            },
            "query": "query FetchActivityFeedItems($first: Int, $cursor: Cursor, $condition: ActivityCondition, $orderBy: [ActivitiesOrderBy!] = OCCURRED_AT_DESC) {\n  activityFeedItems(\n    first: $first\n    after: $cursor\n    condition: $condition\n    orderBy: $orderBy\n  ) {\n    edges {\n      node {\n        ...Activity\n        __typename\n      }\n      __typename\n    }\n    pageInfo {\n      hasNextPage\n      endCursor\n      __typename\n    }\n    __typename\n  }\n}\n\nfragment Activity on ActivityFeedItem {\n  accountId\n  aftOriginatorName\n  aftTransactionCategory\n  aftTransactionType\n  amount\n  amountSign\n  assetQuantity\n  assetSymbol\n  canonicalId\n  currency\n  eTransferEmail\n  eTransferName\n  externalCanonicalId\n  identityId\n  institutionName\n  occurredAt\n  p2pHandle\n  p2pMessage\n  spendMerchant\n  securityId\n  billPayCompanyName\n  billPayPayeeNickname\n  redactedExternalAccountNumber\n  opposingAccountId\n  status\n  subType\n  type\n  strikePrice\n  contractType\n  expiryDate\n  chequeNumber\n  provisionalCreditAmount\n  primaryBlocker\n  interestRate\n  frequency\n  counterAssetSymbol\n  rewardProgram\n  counterPartyCurrency\n  counterPartyCurrencyAmount\n  counterPartyName\n  fxRate\n  fees\n  reference\n  transferType\n  __typename\n}",
        }
        if cursor:
            payload["variables"]["cursor"] = cursor
        r = self.session.post(self.url, json=payload)
        if not r.ok:
            print(r)
            print(r.text)
            raise Exception(r.text)
        else:
            data = r.json()
        return data

    def fetch_activities_in_range(self, account_ids, start_date, end_date):
        activities = []
        response_data = self._get_data(account_ids, start_date, end_date)
        activities += self.parse_activity_data(response_data)
        next_page = self.get_next_page_cursor(response_data)
        while next_page:
            response_data = self._get_data(account_ids, start_date, end_date, next_page)
            activities += self.parse_activity_data(response_data)
            next_page = self.get_next_page_cursor(response_data)
        return activities
