"""
================================================================================
STANDARD OPERATING PROCEDURE (SOP)
Benchling App Structure and Manifest Configuration Guide
================================================================================

This SOP explains the basic structure of a Benchling App, what each component
does, and how it connects to the manifest.yaml configuration file.

================================================================================
TABLE OF CONTENTS
================================================================================

1. OVERVIEW: What is a Benchling App?
2. BASIC APP STRUCTURE: Required Files and Folders
3. COMPONENT BREAKDOWN: What Each File Does
4. MANIFEST.YAML CONNECTION: How Code Links to Configuration
5. REQUEST FLOW: How Everything Works Together
6. QUICK REFERENCE: File Purpose Cheat Sheet

================================================================================
1. OVERVIEW: What is a Benchling App?
================================================================================

A Benchling App is a web application that:
- Receives webhooks from Benchling when events occur (user interactions, data changes)
- Processes those webhooks and performs actions
- Can display custom UI (Canvas) to users in Benchling
- Can create/update entities, molecules, and other Benchling resources
- Uses OAuth2 Client Credentials for authentication

The app structure follows a standard pattern that can be reused across
different Benchling Apps.

================================================================================
2. BASIC APP STRUCTURE: Required Files and Folders
================================================================================

Your Benchling App MUST have this structure:

    local_app/
    ├── app.py                          # REQUIRED: Flask web server entry point
    ├── benchling_app/
    │   ├── __init__.py                 # REQUIRED: Python package marker
    │   ├── setup.py                    # REQUIRED: Authentication & SDK setup
    │   ├── handler.py                  # REQUIRED: Webhook routing logic
    │   ├── [your_business_logic].py   # OPTIONAL: App-specific logic
    │   └── views/                      # OPTIONAL: Canvas UI components
    │       ├── __init__.py
    │       ├── constants.py            # UI element IDs
    │       └── [your_views].py         # Canvas rendering functions
    └── lib/                            # OPTIONAL: Shared utilities
        ├── __init__.py
        └── logger.py                   # Logging utility

    manifest.yaml                        # REQUIRED: App configuration

================================================================================
3. COMPONENT BREAKDOWN: What Each File Does
================================================================================

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3.1 app.py - Web Server & Webhook Receiver
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PURPOSE:
    This is your Flask web server that receives HTTP POST requests (webhooks)
    from Benchling. It's the entry point for all communication from Benchling.

REQUIRED COMPONENTS:
    1. Health Check Endpoint:
       @app.route("/health")
       - Allows you to verify the app is running
       - Returns "OK" with status 200
       - Used by monitoring/deployment systems

    2. Webhook Endpoint:
       @app.route("/<path:target>", methods=["POST"])
       - Accepts POST requests from Benchling
       - MUST verify webhook signature before processing
       - MUST return 200 quickly (acknowledge webhook)
       - Dispatches actual work to background thread/queue

    3. Webhook Verification:
       verify(app_def_id, request.data.decode("utf-8"), request.headers)
       - Uses APP_DEFINITION_ID from environment
       - Verifies the webhook came from Benchling (security)
       - MUST happen before any processing

    4. Async Processing:
       - Process webhooks in background threads/queues
       - Benchling expects quick acknowledgment (< 5 seconds)
       - Actual work can take longer

CONNECTION TO MANIFEST:
    - The webhook path doesn't matter (uses catch-all route)
    - But you MUST configure the webhook URL in Benchling UI to point to this server
    - The manifest.yaml defines WHAT webhooks to subscribe to

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3.2 benchling_app/setup.py - Authentication & SDK Initialization
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PURPOSE:
    Sets up authentication and initializes the Benchling SDK. This is how
    your app authenticates to Benchling and makes API calls.

REQUIRED FUNCTIONS:

    1. app_definition_id() -> str
       - Returns your APP_DEFINITION_ID from environment variable
       - Used for webhook verification
       - This ID uniquely identifies your app across all Benchling tenants
       - CONNECTION TO MANIFEST: This ID is shown in Benchling UI after
         you upload manifest.yaml

    2. init_app_from_webhook(webhook: WebhookEnvelopeV0) -> App
       - Creates an App instance from a webhook
       - This App instance is used for all Benchling API calls
       - Takes webhook.app.id and creates Benchling client

    3. _benchling_from_webhook(webhook: WebhookEnvelopeV0) -> Benchling
       - Creates Benchling SDK client
       - Uses webhook.base_url to determine which tenant to connect to
       - Uses OAuth2 Client Credentials for authentication

    4. _auth_method() -> ClientCredentialsOAuth2
       - Creates OAuth2 authentication object
       - Reads CLIENT_ID and CLIENT_SECRET from environment
       - These credentials are created in Benchling Developer Console

ENVIRONMENT VARIABLES REQUIRED:
    - APP_DEFINITION_ID: Your app's global definition ID
    - CLIENT_ID: OAuth2 client ID from Benchling
    - CLIENT_SECRET: OAuth2 client secret from Benchling

IMPORTANT: These variables are NEVER hardcoded in source code. They must be
initialized as secrets in your deployment environment (Azure Key Vault or
Container App secrets for production, .env file for local development).

CONNECTION TO MANIFEST:
    - After uploading manifest.yaml, Benchling generates:
      * APP_DEFINITION_ID (shown in Developer Console)
      * CLIENT_ID and CLIENT_SECRET (created when you generate credentials)
    - These values must be stored as secrets in Azure:
      * Azure Key Vault (recommended for production)
      * Azure Container Apps secrets
      * Azure Container Instances secrets
    - NEVER commit these values to source code or version control

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3.3 benchling_app/handler.py - Webhook Router
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PURPOSE:
    Routes incoming webhooks to the appropriate handler function based on
    the webhook message type. This is where you decide what to do with each
    type of webhook.

REQUIRED FUNCTION:

    handle_webhook(webhook_dict: dict[str, Any]) -> None
        - Parses webhook dictionary into WebhookEnvelopeV0 object
        - Initializes App instance using setup.py
        - Routes based on webhook.message type using isinstance() checks
        - Calls appropriate handler function for each webhook type
        - Handles errors gracefully (especially AppUserFacingError)

ROUTING PATTERN:
    if isinstance(webhook.message, CanvasInitializeWebhookV2):
        # Handle canvas initialization
    elif isinstance(webhook.message, CanvasInteractionWebhookV2):
        # Handle button clicks/user interactions
    elif isinstance(webhook.message, SomeOtherWebhookType):
        # Handle other webhook types
    else:
        raise UnsupportedWebhookError(...)

CONNECTION TO MANIFEST:
    - The webhook types you handle MUST match what you subscribe to in
      manifest.yaml under "subscriptions.messages"
    - Example: If manifest.yaml has "v2.canvas.initialized", you must
      handle CanvasInitializeWebhookV2 in handler.py

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3.4 benchling_app/[your_business_logic].py - App-Specific Logic
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PURPOSE:
    Contains your app's unique business logic. This is where you:
    - Create/update Benchling entities
    - Call external APIs
    - Process data
    - Perform calculations
    - Do whatever your app is supposed to do

EXAMPLE FUNCTIONS:
    - create_molecule(app, data) -> Molecule
    - sync_data_to_benchling(app, external_data)
    - process_assay_results(app, results)

CONNECTION TO MANIFEST:
    - Uses app.config_store to read App Config values defined in manifest.yaml
    - Example: config(["Molecules", "Molecular Weight"]) reads the field
      definition from manifest.yaml configuration section

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3.5 benchling_app/views/ - Canvas UI Components
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PURPOSE:
    Contains functions that build and render Canvas UI screens. Canvas is
    the custom UI that users see in Benchling when they interact with your app.

STRUCTURE:
    views/
    ├── constants.py          # UI element IDs (button IDs, input IDs)
    ├── canvas_initialize.py  # Initial screen setup
    ├── [screen_name].py      # Other screens (preview, completed, etc.)

REQUIRED PATTERNS:

    1. constants.py:
       - Defines all UI element IDs as constants
       - Example: SEARCH_BUTTON_ID = "search_button"
       - Used for routing button clicks in canvas_interaction.py

    2. Canvas Rendering Functions:
       - Use CanvasBuilder to create UI blocks
       - Return list of UiBlock objects
       - Update canvas using app.benchling.apps.update_canvas()

    3. UI Block Types:
       - MarkdownUiBlock: Display text/markdown
       - TextInputUiBlock: Text input fields
       - ButtonUiBlock: Clickable buttons
       - SectionUiBlock: Group UI elements

CONNECTION TO MANIFEST:
    - Canvas views are used when manifest.yaml defines features with
      type: CANVAS
    - The feature_id from manifest.yaml is used when creating canvases

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3.6 benchling_app/canvas_interaction.py - User Interaction Handler
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PURPOSE:
    Handles user interactions (button clicks) in Canvas UI. Routes button
    clicks to appropriate actions.

REQUIRED FUNCTION:

    route_interaction_webhook(app: App, canvas_interaction: CanvasInteractionWebhookV2)
        - Receives CanvasInteractionWebhookV2 webhook
        - Routes based on canvas_interaction.button_id
        - Compares button_id to constants from views/constants.py
        - Calls appropriate action handler

ROUTING PATTERN:
    if canvas_interaction.button_id == SEARCH_BUTTON_ID:
        # Handle search button click
    elif canvas_interaction.button_id == CREATE_BUTTON_ID:
        # Handle create button click
    elif canvas_interaction.button_id == CANCEL_BUTTON_ID:
        # Handle cancel button click
    else:
        # Unknown button - re-enable canvas and log error

CONNECTION TO MANIFEST:
    - Only needed if manifest.yaml subscribes to "v2.canvas.userInteracted"
    - Button IDs must match what you define in views/constants.py

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
3.7 lib/logger.py - Logging Utility
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PURPOSE:
    Provides standardized logging configuration for your app.

FUNCTION:
    get_logger(name: str = "benchling-app") -> logging.Logger
        - Creates logger with configurable log level
        - Reads BENCHLING_APP_LOG_LEVEL from environment
        - Default: INFO level

USAGE:
    logger = get_logger()
    logger.debug("Debug message")
    logger.info("Info message")
    logger.error("Error message")

CONNECTION TO MANIFEST:
    - No direct connection to manifest.yaml
    - Used throughout your app for debugging and monitoring

================================================================================
4. MANIFEST.YAML CONNECTION: How Code Links to Configuration
================================================================================

The manifest.yaml file is the "contract" between your code and Benchling.
It defines what your app can do, what webhooks it receives, and what
configuration it needs.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
4.1 manifest.yaml Structure
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

manifestVersion: 1
info:
  name: "Your App Name"           # Display name in Benchling
  version: "0.1.0"                # App version

features:                         # What your app can do
  - name: "Feature Name"
    id: feature_id                # Used in code: webhook.feature_id
    type: CANVAS | ASSAY_RUN      # Feature type

subscriptions:                    # What webhooks to receive
  deliveryMethod: WEBHOOK
  messages:                       # MUST match handler.py routing
    - type: v2.canvas.initialized
    - type: v2.canvas.userInteracted
    - type: v2-beta.canvas.created

configuration:                    # App Config (tenant-specific settings)
  - name: "config_name"
    type: folder | entity_schema | text | ...
    description: "What this config is for"
    requiredConfig: true | false

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
4.2 How Code Connects to Manifest
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CONNECTION 1: Webhook Subscriptions → handler.py
─────────────────────────────────────────────────
manifest.yaml:
  subscriptions:
    messages:
      - type: v2.canvas.initialized

handler.py:
  if isinstance(webhook.message, CanvasInitializeWebhookV2):
      # This handles v2.canvas.initialized

RULE: Every webhook type in manifest.yaml MUST have a handler in handler.py


CONNECTION 2: Features → Canvas Views
───────────────────────────────────────
manifest.yaml:
  features:
    - id: canvas_sync_step
      type: CANVAS

canvas_initialize.py:
  canvas_builder = CanvasBuilder(
      feature_id=canvas_initialized.feature_id  # From manifest
  )

RULE: The feature_id from manifest.yaml is passed in webhooks and used
      when creating/updating canvases


CONNECTION 3: App Config → Business Logic
─────────────────────────────────────────
manifest.yaml:
  configuration:
    - name: molecules
      type: folder
    - name: Molecules
      type: entity_schema
      fieldDefinitions:
        - name: Molecular Weight
          type: float

molecules.py (business logic):
  config = app.config_store.config_by_path
  folder_id = config(["molecules"]).required().value_str()
  schema_id = config(["Molecules"]).required().value_str()
  weight_field = config(["Molecules", "Molecular Weight"]).required().value_str()

RULE: Use app.config_store to read configuration values. The path matches
      the nested structure in manifest.yaml


CONNECTION 4: Feature Type → Handler Logic
──────────────────────────────────────────
manifest.yaml:
  features:
    - type: CANVAS              # Canvas UI feature
    - type: ASSAY_RUN          # Assay Run step feature

handler.py:
  # CANVAS features trigger canvas webhooks
  if isinstance(webhook.message, CanvasInitializeWebhookV2):
      # Handle canvas initialization

  # ASSAY_RUN features might trigger different webhooks
  # (depends on what you subscribe to)

RULE: The feature type determines what kind of webhooks you'll receive
      and what UI/interactions are available


CONNECTION 5: App Definition ID
────────────────────────────────
After uploading manifest.yaml to Benchling:
  1. Benchling generates APP_DEFINITION_ID
  2. This ID is shown in Developer Console
  3. You copy it to your .env file
  4. setup.py reads it for webhook verification

RULE: APP_DEFINITION_ID links your code to the app definition created
      from manifest.yaml

================================================================================
5. REQUEST FLOW: How Everything Works Together
================================================================================

Here's the complete flow when a user interacts with your app:

STEP 1: User Action in Benchling
─────────────────────────────────
User clicks a button or performs an action in Benchling that triggers
your app (e.g., opens a Canvas, clicks a button).


STEP 2: Benchling Sends Webhook
────────────────────────────────
Benchling sends HTTP POST request to your webhook URL (configured in
Benchling UI, not in manifest.yaml).


STEP 3: app.py Receives Request
───────────────────────────────
Flask route in app.py receives the POST request:
  - Extracts webhook payload from request.body
  - Verifies webhook signature using APP_DEFINITION_ID
  - Returns 200 OK immediately (acknowledgment)
  - Dispatches work to background thread


STEP 4: handler.py Routes Webhook
──────────────────────────────────
Background thread calls handle_webhook():
  - Parses webhook_dict into WebhookEnvelopeV0 object
  - Calls init_app_from_webhook() to create App instance
  - Checks webhook.message type using isinstance()
  - Routes to appropriate handler based on type


STEP 5: Handler Executes Business Logic
────────────────────────────────────────
Handler function (from handler.py or canvas_interaction.py):
  - Uses App instance to make Benchling API calls
  - Reads App Config using app.config_store
  - Calls business logic functions
  - Updates Canvas UI or creates entities


STEP 6: Response to User
────────────────────────
App updates Canvas or creates entities:
  - User sees updated UI in Benchling
  - Or sees new entities created
  - Session messages provide feedback

================================================================================
6. QUICK REFERENCE: File Purpose Cheat Sheet
================================================================================

┌─────────────────────────────────────────────────────────────────────────────┐
│ FILE                    │ PURPOSE                    │ MANIFEST CONNECTION │
├─────────────────────────────────────────────────────────────────────────────┤
│ app.py                  │ Webhook receiver           │ Webhook URL config   │
│ setup.py                │ Auth & SDK init            │ APP_DEFINITION_ID    │
│ handler.py              │ Webhook routing             │ subscriptions.messages│
│ canvas_interaction.py   │ Button click handling      │ v2.canvas.userInteracted│
│ views/canvas_*.py       │ Canvas UI rendering        │ features (type: CANVAS)│
│ views/constants.py      │ UI element IDs             │ (internal reference) │
│ [business_logic].py    │ App-specific logic          │ configuration       │
│ lib/logger.py           │ Logging utility            │ (no connection)      │
│ manifest.yaml           │ App configuration          │ (defines everything) │
└─────────────────────────────────────────────────────────────────────────────┘

================================================================================
7. CHECKLIST: Building a New Benchling App
================================================================================

□ Create app.py with webhook endpoint and verification
□ Create setup.py with authentication functions
□ Create handler.py with webhook routing
□ Create manifest.yaml with features, subscriptions, and configuration
□ Upload manifest.yaml to Benchling Developer Console
□ Get APP_DEFINITION_ID, CLIENT_ID, CLIENT_SECRET from Benchling
□ Store secrets in Azure (Key Vault or Container App secrets)
    - NEVER hardcode these values in source code
    - For production: Use Azure Key Vault
    - For local dev: Use .env file (never commit to git)
□ Add credentials to .env file (local development only)
□ Implement business logic for your app's purpose
□ Create Canvas views if using CANVAS features
□ Create canvas_interaction.py if handling button clicks
□ Test webhook verification works
□ Test App Config reading works
□ Test Canvas rendering works (if applicable)
□ Configure webhook URL in Benchling UI

================================================================================
END OF SOP
================================================================================

For questions or clarifications, refer to:
- Benchling SDK Documentation: https://docs.benchling.com
- Benchling Apps Guide: https://docs.benchling.com/docs/getting-started-benchling-apps
- This app's ARCHITECTURE_ANALYSIS.md for detailed technical analysis

"""

