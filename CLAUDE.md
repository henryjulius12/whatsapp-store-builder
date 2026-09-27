# WhatsApp Store Builder - Claude Code Instructions


## Project Overview

This is a Django-based WhatsApp Store Builder.

The goal is to allow small businesses to create an online storefront where customers can browse products and place orders through WhatsApp.

The application should eventually become a polished, production-quality web application suitable for real businesses.

## Main Development Principles

Before changing code:

1. Inspect the existing project structure.
2. Understand the current implementation.
3. Reuse existing functionality where possible.
4. Do not unnecessarily rewrite working features.
5. Preserve existing URLs, models, database data, and user flows unless a change is intentionally required.
6. Make changes incrementally.
7. Test important functionality after making changes.

## UI/UX Requirements

The application must have a modern, professional and visually appealing interface.

Prioritize:

- Mobile-first responsive design.
- Clean visual hierarchy.
- Consistent spacing.
- Professional typography.
- Attractive buttons and forms.
- High-quality product cards.
- Clear navigation.
- Good empty states.
- Good loading states.
- Good error states.
- Clear success feedback.
- Accessible color contrast.
- Touch-friendly controls.
- Consistent visual language across all pages.

Use the UI/UX Pro Max skills when designing or improving interfaces.

Do not create generic-looking or unfinished interfaces.

## Design System

Maintain consistency across the application.

Before introducing new colors, typography, spacing or component styles:

1. Check existing styles.
2. Check the existing design system.
3. Reuse existing components where appropriate.
4. Avoid unnecessary visual inconsistencies.

When creating a new major UI section, consider:

- layout
- typography
- colors
- spacing
- buttons
- cards
- forms
- responsive behavior
- accessibility
- hover/focus states
- mobile behavior

## Django Rules

Follow Django best practices.

Prefer:

- Django templates
- Django forms
- Django models
- Django URL routing
- Django authentication
- Django CSRF protection
- Django ORM

Avoid unnecessary JavaScript frameworks unless there is a clear reason.

Do not expose secrets in source code.

Do not disable CSRF protection.

Do not bypass Django authentication or authorization.

## Database Safety

Never delete or modify existing database data without explicit approval.

Before making model changes:

1. Inspect the current models.
2. Check existing migrations.
3. Create proper Django migrations.
4. Explain potentially destructive changes.

Do not run destructive commands such as:

- DROP DATABASE
- deleting the SQLite database
- deleting migrations
- resetting the database

unless explicitly requested.

## Existing Project

The project is located at:

~/programing/whatsapp_store

The Django application currently includes a `store` app.

Existing functionality includes:

- Store creation/setup
- Store pages
- Product management
- Shopping cart
- WhatsApp checkout/order flow
- Django administration
- User accounts/authentication

Preserve working functionality while improving the application.

## WhatsApp Ordering

WhatsApp is a core feature of this application.

The customer journey should remain simple:

Browse store
→ View product
→ Add to cart
→ Review cart
→ Checkout
→ Open WhatsApp
→ Send order

Do not remove or break the WhatsApp ordering flow.

When improving checkout, prioritize:

- clear order summary
- product names
- quantities
- prices
- total amount
- customer information
- WhatsApp number
- clear call-to-action
- mobile usability

## Code Quality

Write readable and maintainable code.

Use meaningful names.

Avoid duplicated code where practical.

Keep templates organized.

Keep CSS organized.

Do not introduce unnecessary dependencies.

When adding a dependency, explain why it is needed.

## Testing

After significant changes:

1. Run Django checks.

Use:

python manage.py check

2. Run relevant tests if available.

3. Check URLs.

4. Check templates.

5. Check important user flows.

If a development server is already running, do not unnecessarily start a second server on the same port.

## Terminal Commands

The project uses a Python virtual environment.

Before running Python package commands, prefer the project's virtual environment.

Typical environment:

.venv/

Use:

source .venv/bin/activate

before installing Python packages or running project-specific Python tooling when appropriate.

## Working Style

When asked to implement a feature:

1. Inspect the relevant existing files first.
2. Explain briefly what will be changed.
3. Make the smallest appropriate set of changes.
4. Test the changes.
5. Report what was changed.
6. Report any remaining issues.

Do not claim something works unless it has been checked.

## Important

Do not blindly overwrite the entire project.

Do not replace working functionality just to make code look cleaner.

Do not make unrelated changes.

If an existing implementation conflicts with a requested feature, explain the conflict before making a potentially destructive change.

The goal is to gradually turn this project into a polished, reliable and production-quality WhatsApp Store Builder.
