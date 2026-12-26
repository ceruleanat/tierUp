# Open a blocked site for one class

For Tier Up. Real product: the Google Admin console. The help-page sections are copied from the pages they name. The
school, the people, the class, the group and the sites are made up.

The job: a teacher asks for a site that is blocked for students. Once the school admin approves it, somebody in the IT
department opens it for that class only, and everything else stays blocked.

## The example

The learner works in the IT department at Larkfield School and can sign in to the Google Admin console. Ms. Vance
teaches art, and asks for sketchbot.example for Digital Art, a class of 24 students. Principal Adeyemi is the school
admin who approves it. The group is called Digital Art AI. A test student is in it too, so IT can test as a student.

Three sites are blocked for the Students organizational unit: games.example, chatpal.example and sketchbot.example.
Nothing is blocked for the top unit, Larkfield School.

## The steps, approved on December 26, 2026

1. Check the school admin approved it.
2. Make a group for the class.
3. Add the class to the group.
4. Choose the group in URL blocking.
5. Add the site as an exception.
6. Copy the old blocks over.
7. Save the group's list.
8. Test as a student.

Mistake: the old blocks left out of the group's list.

Mistake: the site opened for every student.

## Answers, December 26, 2026

Who decides whether a class gets a blocked site? The answer is reworded here. A request needs approval before anything
changes, and IT makes the change afterwards. In this example, the principal gives the approval.

## What Google's pages leave open

**Step 6, Copy the old blocks over, and the mistake of leaving them out: Checked against Google's help pages, not tested
on a device.** The pages:

- Group-based policies: https://support.google.com/chrome/a/answer/13264197
- Configuration groups: https://support.google.com/a/answer/9224126
- Allow or block websites: https://support.google.com/chrome/a/answer/7532419

A group's setting takes priority over the unit's, so copying the blocks makes sure they still apply.

Google's pages say that a group's policy applies instead of the organizational unit's, and that a new group starts with
the top unit's settings. They don't say in so many words that a group's URL list replaces the unit's list and isn't
added to it. This procedure takes it that way, so the old blocks are copied over and the result is tested as a student.

## Create a group in your organization
https://support.google.com/a/answer/9400082

At the top, click Create group.

Use names that make it easy to identify the group's purpose.

Group must be created in the Admin console, not using Google Groups.

## Customize service settings using configuration groups
https://support.google.com/a/answer/9224126

After applying general policies to organizational units that contain your departments or teams, you can make exceptions
for users within those teams without changing your organizational structure. You do this with configuration groups.

A user can belong to multiple configuration groups (unlike organizational units).

By default, a new group has the settings of your top-level organizational unit.

## Add or invite users to a group
https://support.google.com/a/answer/9400087

Click Add members.

For users or groups, enter the first few characters of their email address. When you see the user or group you want,
select them.

Click Add To Group.

Upload users from a CSV file

## Managing group-based policies
https://support.google.com/chrome/a/answer/13264197

Groups always take precedence over organizational units. If you have a user or browser that belongs to a group whose
policy conflicts with its organizational unit, the policy set for the group it belongs to always applies.

Select the group to which you want to apply the setting. Only the settings that can be applied to groups are displayed.

## Allow or block access to websites
https://support.google.com/chrome/a/answer/7532419

Click URL Blocking and enter URLs as needed:

Blocked URLs—URLs that you want to prevent users from accessing.

Blocked URL exceptions—URLs that you want to allow users to access (allowlist). Access is allowed even if the URLs are
also defined in Blocked URLs.

Click Save. Or, you might click Override for an organizational unit.

## Set Chrome policies for users or browsers
https://support.google.com/chrome/a/answer/2657289

Settings typically take effect in minutes, but can take up to 24 hours to apply for everyone.
