from flask import Flask , render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash 


app = Flask(__name__) 
app.secret_key = "classroom-secret-key"

@app.route("/") 
def index(): 

    return render_template("index.html")

@app.route("/login", methods=["GET","POST"]) 
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("zoo.db")
        conn.execute("PRAGMA foreign_keys = ON")
        c = conn.cursor()
        c.execute(
            "SELECT username FROM user WHERE username = ? AND password = ?",
        (username,password)
        )
        user = c.fetchone()
        conn.close()
        if user:
            session["username"] = user[0]
            return redirect(url_for("index"))
        else:
            error = "Error: account does not exist"
            return render_template("login.html", error=error)


 

    return render_template("login.html")

def createTables(): 

    # Connect to the database  
    conn = sqlite3.connect("Zoo.db")  
    conn.execute("PRAGMA foreign_keys = ON")
    # Create a cursor  
    c = conn.cursor()  

    # Create the table  

    c.execute('''CREATE TABLE IF NOT EXISTS user ( 
        userID INTEGER PRIMARY KEY AUTOINCREMENT, 
        username TEXT NOT NULL, 
        password TEXT NOT NULL 
    )''') 
    
    # Create TicketTypes table 
    c.execute(""" 
        CREATE TABLE IF NOT EXISTS TicketTypes ( 
            ticket_id INTEGER PRIMARY KEY AUTOINCREMENT, 
            ticket_name TEXT NOT NULL, 
            price REAL NOT NULL 
        ) 
    """) 
 
    # Create Bookings table 
    c.execute(""" 
        CREATE TABLE IF NOT EXISTS Bookings ( 
            booking_id INTEGER PRIMARY KEY AUTOINCREMENT, 
            user_id INTEGER NOT NULL, 
            ticket_id INTEGER NOT NULL, 
            quantity INTEGER NOT NULL, 
            unit_price REAL NOT NULL, 
            total_price REAL NOT NULL, 
            booking_date TEXT DEFAULT CURRENT_TIMESTAMP, 
            status TEXT DEFAULT 'Pending', 
 
            FOREIGN KEY (user_id) REFERENCES user(userID), 
            FOREIGN KEY (ticket_id) REFERENCES TicketTypes(ticket_id) 
        ) 
    """) 
 
    # Insert ticket types if they do not already exist 
    c.execute(""" 
        INSERT OR IGNORE INTO TicketTypes 
        (ticket_id, ticket_name, price) 
        VALUES 
        (1, 'Adult', 18.00), 
        (2, 'Child', 12.00), 
        (3, 'Student', 14.00) 
    """) 
 
    # Save changes 
    conn.commit() 
 
    # Close database 
    conn.close() 

#    c.execute("""  
#    CREATE TABLE IF NOT EXISTS User (  
#        userID INTEGER PRIMARY KEY AUTOINCREMENT,  
#       userName TEXT,  
#        password TEXT,
#      
#    )""") 

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":

        password = request.form["password"]  
        username = request.form["username"] 

        # Connect to the database  
        conn = sqlite3.connect("Zoo.db")
        conn.execute("PRAGMA foreign_keys = ON")  

        c = conn.cursor()

        # Does the username exist?
        c.execute("SELECT username FROM user WHERE username = ?",
        (username,))
        user = c.fetchone() 
        if user:
            conn.close()
            return render_template("register.html", error=f"Username {username} already exists")


        # Insert the variables into the database 

        c.execute(""" 
            INSERT INTO User (userName, password) 
            VALUES (?, ?) 
        """, (username, password)) 

        # Save the changes 
        # Get the users 

        conn.commit()

        # Close the connection 
        conn.close() 

    return render_template("register.html")

@app.route('/booking', methods=['GET', 'POST']) 
def booking(): 
 
    conn = sqlite3.connect("Zoo.db") 
    conn.row_factory = sqlite3.Row 
    cursor = conn.cursor() 
 
    # Get all ticket types from the database 
    cursor.execute("SELECT * FROM TicketTypes") 
    tickets = cursor.fetchall() 
 
    if request.method == 'POST': 
 
        booking_items = [] 
        grand_total = 0 
 
        # Check the quantity submitted for every ticket type 
        for ticket in tickets: 
 
            ticket_id = ticket["ticket_id"] 
            quantity_text = request.form.get(f"quantity_{ticket_id}", "0") 
 
            try: 
                quantity = int(quantity_text) 
            except ValueError: 
                conn.close() 
                flash("Please enter a valid quantity.") 
                return redirect(url_for("booking")) 
 
            if quantity < 0 or quantity > 20: 
                conn.close() 
                flash("Each ticket quantity must be between 0 and 20.") 
                return redirect(url_for("booking")) 
 
            # Only add ticket types where the customer selected a quantity 
            if quantity > 0: 
                price = float(ticket["price"]) 
                line_total = price * quantity 
 
                booking_items.append({ 
                    "ticket_id": ticket_id, 
                    "ticket_name": ticket["ticket_name"], 
                    "quantity": quantity, 
                    "unit_price": price, 
                    "total_price": line_total 
                }) 
 
                grand_total += line_total 
 
        conn.close() 
 
        if not booking_items: 
            flash("Please select at least one ticket.") 
            return redirect(url_for("booking")) 
 
        # Keep the selection temporarily until the customer clicks Pay 
        session["booking_items"] = booking_items 
        session["grand_total"] = grand_total 
 
        return redirect(url_for("booking_summary")) 
 
    conn.close() 
 
    return render_template("booking.html", tickets=tickets) 
 
 
@app.route('/booking_summary') 
def booking_summary(): 
 
    booking_items = session.get("booking_items", []) 
    grand_total = session.get("grand_total", 0) 
 
    if not booking_items: 
        return redirect(url_for("booking")) 
 
    return render_template( 
        "booking_summary.html", 
        booking_items=booking_items, 
        grand_total=grand_total 
    ) 

@app.route('/pay', methods=['POST']) 
def pay(): 
 
    booking_items = session.get("booking_items", []) 
 
    if not booking_items: 
        flash("There are no tickets to save.") 
        return redirect(url_for("booking")) 
 
    # This example uses the username saved by your login route. 
    username = session.get("username") 
 
    if not username: 
        flash("Please log in before completing your booking.") 
        return redirect(url_for("login")) 
 
    conn = sqlite3.connect("Zoo.db") 
    cursor = conn.cursor() 
 
    # Find the user's primary key for the Bookings.user_id foreign key 
    cursor.execute( 
        "SELECT userID FROM user WHERE username = ?", 
        (username,) 
    ) 
    user = cursor.fetchone() 
 
    if user is None: 
        conn.close() 
        flash("Your user account could not be found.") 
        return redirect(url_for("login")) 
 
    user_id = user[0] 
 
    # Insert one Bookings row for EACH selected ticket type 
    for item in booking_items: 
 
        cursor.execute(""" 
            INSERT INTO Bookings 
            (user_id, ticket_id, quantity, unit_price, total_price) 
            VALUES (?, ?, ?, ?, ?) 
        """, ( 
            user_id, 
            item["ticket_id"], 
            item["quantity"], 
            item["unit_price"], 
            item["total_price"] 
        )) 
 
    # Save all the ticket rows to the database 
    conn.commit() 
    conn.close() 
 
    # Clear the temporary selection after it has been saved 
    session.pop("booking_items", None) 
    session.pop("grand_total", None) 
 
    # Change 'payment' to the endpoint name of your existing payment screen. 
    return render_template("confirmation.html") 

@app.route('/animal/<int:animal_id>') 
def animal(animal_id): 
 
    if animal_id == 1: 
        title = "African Lion" 
        subtitle = "Discover the king of the jungle" 
        hero_image = "lion.jpg" 
 
    elif animal_id == 2: 
        title = "African Elephant" 
        subtitle = "Discover the world's largest land animal" 
        hero_image = "elephant.jpg" 
 
    elif animal_id == 3: 
        title = "Giraffe" 
        subtitle = "Discover these incredible tall animals" 
        hero_image = "giraffe.jpg" 
 
    else: 
        return "Animal not found", 404 
 
    return render_template( 
        'animal.html', 
        title=title, 
        subtitle=subtitle, 
        hero_image=f"/images/{hero_image}" 
    ) 

if __name__ == "__main__": 
    createTables()

@app.route("/contact") 
def contact(): 

    return render_template("contact.html")

@app.route('/logout') 
def logout(): 
    session.pop('username', None) 
    return redirect(url_for('index'))

if __name__ == "__main__": 
    # app.run(debug=True)
    app.run(host="10.4.162.25", port=5000, debug=True) 

