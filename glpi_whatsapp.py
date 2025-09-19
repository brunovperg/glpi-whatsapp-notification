import time
import requests
import html
import re
import pandas as pd
from whatsapp_message import WhatsappMessage
from sqlalchemy import create_engine, text


DATABASE_URL = "mysql+pymysql://user:password@host/dbname"

# Change the query to fit your needs
QUERY_TICKETS = """
select tick.id,
tick.name,
tick.date,
tick.date_mod,
tick.locations_id,
tick.content,
tick.users_id_lastupdater,
tick.users_id_recipient,
tasks.date task_date,
tasks.content as task_content,
follow.date follow_date,
follow.content as follow_content
from glpi_tickets tick
left join glpi_tickettasks tasks on tasks.tickets_id = tick.id
left join glpi_itilfollowups follow on follow.items_id = tick.id
where tick.closedate is null
and tick.solvedate is null
and tick.entities_id = 2 -- Entity ID
ORDER BY tick.id DESC;
"""


def fetch_tickets(engine):
    df = pd.read_sql(text(QUERY_TICKETS), engine)
    return df.to_dict(orient="records")


def get_responsible_user(engine, ticket_id):
    query = "SELECT users_id FROM glpi_tickets_users WHERE tickets_id = :ticket_id AND type = 2 DESC LIMIT 1;"
    with engine.connect() as conn:
        result = conn.execute(text(query), {"ticket_id": ticket_id})
        row = result.fetchone()
        return row[0] if row else None


def get_user_name(engine, user_id):
    query = "SELECT firstname, realname FROM glpi_users WHERE id = :user_id LIMIT 1;"
    with engine.connect() as conn:
        result = conn.execute(text(query), {"user_id": user_id})
        row = result.fetchone()
        if row:
            return f"{row['firstname']} {row['realname']}"
        return None


def get_user_phone(engine, user_id):
    query = "SELECT phone FROM glpi_users WHERE id = :user_id LIMIT 1;"
    with engine.connect() as conn:
        result = conn.execute(text(query), {"user_id": user_id})
        row = result.fetchone()
        return row[0] if row else None


def get_ticket_location(engine, location_id):

    query = "SELECT name FROM glpi_locations WHERE id = :location_id LIMIT 1;"
    with engine.connect() as conn:
        result = conn.execute(text(query), {"location_id": location_id})
        row = result.fetchone()
        return row[0] if row else None


def clean_html_content(raw):
    if not raw:
        return ""
    decoded = html.unescape(raw)
    # Replace <br>, <br/>, <br /> and <p>, </p>, <div>, </div>, <h1>, </h1>, <h2>, </h2> with newlines
    decoded = re.sub(r"(?i)<br\s*/?>", "\n", decoded)
    decoded = re.sub(r"(?i)<p.*?>", "", decoded)
    decoded = re.sub(r"(?i)</p>", "\n", decoded)
    decoded = re.sub(r"(?i)<div.*?>", "", decoded)
    decoded = re.sub(r"(?i)</div>", "\n", decoded)
    decoded = re.sub(r"(?i)<h1.*?>", "", decoded)
    decoded = re.sub(r"(?i)</h1>", "\n", decoded)
    decoded = re.sub(r"(?i)<h2.*?>", "", decoded)
    decoded = re.sub(r"(?i)</h2>", "\n", decoded)
    # Replace &nbsp; with space
    decoded = decoded.replace("&nbsp;", " ")
    # Remove all other HTML tags
    cleaned = re.sub(r"<.*?>", "", decoded)
    # Normalize multiple newlines
    cleaned = re.sub(r"\n{2,}", "\n\n", cleaned)
    return cleaned.strip()


def smart_format_content(text):
    if not text:
        return ""
    text = re.sub(r"(\d\))", r"\1\n", text)
    # Remove extra spaces
    text = re.sub(r" +", " ", text)
    # Normalize multiple newlines
    text = re.sub(r"\n{2,}", "\n\n", text)
    return text.strip()


# Specific use case for the form used
def extract_items_4_and_5(text):
    match = re.search(r"4\)(.*?)(?=\n6\)|\Z)", text, re.DOTALL)
    if match:
        extracted = "4)" + match.group(1).strip()
        return extracted.replace("\n", "%0A")
    return ""


def main():
    engine = create_engine(DATABASE_URL)
    last_seen_follow = {}
    last_seen_task = {}
    last_responsible = {}
    first_run = True
    while True:
        try:
            print("Checking for new tickets or updates...")
            tickets = fetch_tickets(engine)
            latest_follow = {}
            latest_task = {}
            for t in tickets:
                tid = t["id"]
                date_mod = t["date_mod"]
                if t["follow_date"] and not pd.isna(t["follow_date"]):
                    if (
                        tid not in latest_follow
                        or t["follow_date"] > latest_follow[tid]["follow_date"]
                    ):
                        latest_follow[tid] = t
                if t["task_date"] and not pd.isna(t["task_date"]):
                    if (
                        tid not in latest_task
                        or t["task_date"] > latest_task[tid]["task_date"]
                    ):
                        latest_task[tid] = t
            if first_run:
                # Initialize last_responsible for all tickets
                for t in tickets:
                    tid = t["id"]
                    responsible_id = get_responsible_user(engine, tid)
                    last_responsible[tid] = {
                        "user_id": responsible_id,
                        "date_mod": t["date_mod"],
                    }
            if not first_run:
                for tid in set(list(latest_follow.keys()) + list(latest_task.keys())):
                    follow = latest_follow.get(tid)
                    task = latest_task.get(tid)
                    # New follow logic (works for first follow)
                    new_follow = follow is not None and (
                        tid not in last_seen_follow
                        or follow["follow_date"] > last_seen_follow.get(tid, "")
                    )
                    # Treat first task (no last_seen_task) as new
                    new_task = task is not None and (
                        tid not in last_seen_task
                        or task["task_date"] > last_seen_task.get(tid, "")
                    )
                    if new_follow:
                        output = {
                            "id": follow["id"],
                            "name": follow["name"],
                            "follow_date": follow["follow_date"],
                            "follow_content": follow["follow_content"],
                        }
                        print(output)
                        recipient_id = follow["users_id_recipient"]
                        phone = get_user_phone(engine, recipient_id)
                        if phone:
                            WhatsappMessage(
                                "55" + phone,
                                "Atualização de chamado%0A#"
                                + str(tid)
                                + "%0Aàs "
                                + time.strftime("%H:%M"),
                                0,
                                0,
                            )
                        else:
                            print(f"No phone number found for user ID {recipient_id}.")
                    if new_task:
                        output = {
                            "id": task["id"],
                            "name": task["name"],
                            "task_date": task["task_date"],
                            "task_content": task["task_content"],
                        }
                        print(output)
                        recipient_id = task["users_id_recipient"]
                        phone = get_user_phone(engine, recipient_id)
                        if phone:
                            WhatsappMessage(
                                "55" + phone,
                                "Atualização de chamado%0A#"
                                + str(tid)
                                + "%0Aàs "
                                + time.strftime("%H:%M"),
                                0,
                                0,
                            )
                        else:
                            print(f"No phone number found for user ID {recipient_id}.")
                # Check for new responsible user for every ticket
                for t in tickets:
                    tid = t["id"]
                    date_mod = t["date_mod"]
                    location_id = t["locations_id"]
                    prev_responsible = last_responsible.get(
                        tid, {"user_id": None, "date_mod": None}
                    )
                    responsible_id = get_responsible_user(engine, tid)
                    if responsible_id != prev_responsible["user_id"]:
                        phone = get_user_phone(engine, responsible_id)
                        if phone:
                            recipient_id = t["users_id_recipient"]
                            recipient_name = get_user_name(engine, recipient_id)
                            location = get_ticket_location(engine, location_id)
                            content = clean_html_content(t["content"])
                            content = smart_format_content(content)
                            # Extract only items 4) and 5)
                            extracted = extract_items_4_and_5(content)
                            # Replace all linebreaks with %0A for WhatsApp formatting
                            WhatsappMessage(
                                "55" + phone,
                                "Você foi atribuído como responsável do chamado %0A#"
                                + str(tid)
                                + "%0A%0ALocalização: "
                                + str(location)
                                + "%0A%0A"
                                + "Solicitante: "
                                + recipient_name
                                + "%0A%0A"
                                + extracted
                                + "%0A%0Aàs "
                                + time.strftime("%H:%M"),
                                0,
                                0,
                            )
                            print(
                                f"Sent responsible notification to user {responsible_id} for ticket {tid}"
                            )
                    # Always update last_responsible for every ticket
                    last_responsible[tid] = {
                        "user_id": responsible_id,
                        "date_mod": date_mod,
                    }
            # Update last_seen
            for tid, t in latest_follow.items():
                last_seen_follow[tid] = t["follow_date"]
            for tid, t in latest_task.items():
                last_seen_task[tid] = t["task_date"]
            first_run = False
        except Exception as e:
            print("Error:", e)
        print("Waiting for the next check...")
        time.sleep(2)


if __name__ == "__main__":
    main()
