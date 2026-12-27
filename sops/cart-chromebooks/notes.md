# Borrow 60 cart Chromebooks for an exam

For Tier Up. Real products: the Google Admin console, Google Sheets, and GAM, a free command-line tool for Google
Workspace admins. The help-page sections are copied from the pages they name. The school, the people, the carts, the
Chromebooks, the exam, the exam app and its guide are made up.

The job: an exam needs 60 Chromebooks from three carts. Somebody in the IT department moves them to the organizational
unit for exams, makes sure they are ready, and puts each one back in its own cart afterwards.

## The example

The learner works in the IT department at Larkfield School, can sign in to the Google Admin console and has GAM set up.
The Grade 8 music theory exam is on Wednesday at 9:00 AM in the gym. The Chromebooks come from the Library, Science and
Art carts. Each cart is an organizational unit: /Carts/Library, /Carts/Science and /Carts/Art. The exam app is called
QuizLantern, and the unit with its settings is /Exam. The learner has a list of the 60 serial numbers, read from the
cart labels.

The QuizLantern setup guide says: App: QuizLantern. Auto-launch app: QuizLantern. User data: Do not erase all local
user data. In the Exam unit, User data is still set to Erase all local user data.

## The steps, approved on December 26, 2026

1. Check the exam app against its guide.
2. Export every device.
3. Put the serial number column first, then use VLOOKUP to find each device ID.
4. Look up which cart each one came from, and save both files.
5. Move one Chromebook and test it.
6. Move the rest with GAM.
7. Find the ones that haven't synced, and get them to sync.
8. Get the spare ready: move it to Exam, connect and sign in, reload policies, check both settings, restart.
9. Send one back early, because the art teacher needs it.
10. Put the rest back, each in its own cart.
11. Move the spare back to Spares: reload policies, restart, and check that the exam app no longer opens.

Mistake: FALSE left off the VLOOKUP, which can match the wrong Chromebook.

Mistake: a column name that doesn't match the GAM command.

## Answers, December 26, 2026

The answers are reworded here.

What happens to a Chromebook that hasn't synced? Switch it on and get it onto Wi-Fi, then sign in. Go to
chrome://policy and use Reload policies. Restart it, and look at Last policy sync once more. If there's still no sync
and the exam is near, a spare takes its place.

Google's page backs up chrome://policy and Reload policies. The Wi-Fi, the sign-in, the restart and the spare come from
the answer alone.

How is the spare set up? For device settings, it is enrolled and put in the Exam unit before anybody gets it. Then it
goes on Wi-Fi, its policies are reloaded, and chrome://policy shows whether the settings came through. After the exam it
goes back to its own unit.

What happens on the spare when it goes back? Its policies are reloaded, it is restarted, and somebody checks that the
exam app no longer opens.

**Step 8, Get the spare ready, and step 11, Move the spare back: Checked against Google's help pages, not tested on a
device.** The pages:

- Set device policies: https://support.google.com/chrome/a/answer/1375678
- Move a device: https://support.google.com/chrome/a/answer/2978876
- View and reload policies: https://support.google.com/chrome/a/answer/9024365
- Restart for kiosk settings: https://support.google.com/chrome/a/answer/9273974
- Chromebooks for exams: https://support.google.com/chrome/a/answer/3273084

What those pages leave open: how soon a moved device gets its new settings, and which keys close the exam app. So step
11 starts with the app already closed, and the learner signs in, because somebody has to be signed in to open
chrome://policy.

The exam settings are device settings. Google's path to User data goes through Device settings, and the auto-launch app
is set for an organizational unit of devices. The sign-in before chrome://policy is taken from step 7, because
somebody has to be signed in to open a page. The spare LF4K2950, its unit /Spares and its times are made up. The setting
names on the drawn chrome://policy page are the Admin console's, and the real page may name them differently.

Is the spare restarted too, before the exam? Yes.

Google's kiosk page says devices need a restart for new settings to take effect. The restart comes after chrome://policy
is read, because the exam app opens as soon as the Chromebook next starts.

## Set ChromeOS device policies
https://support.google.com/chrome/a/answer/1375678

Device-level settings apply for anyone who uses the device, even if they sign in as a guest or with a personal Gmail
account.

To make settings for a specific group of devices, put the devices in an organizational unit.

## Enroll ChromeOS devices
https://support.google.com/chrome/a/answer/1360534

To enforce the device policies you set in your Google Admin console, you need to enroll ChromeOS devices.

You must enroll devices before anyone signs in to them. If you don't, you need to wipe the device and restart
enrollment.

By default, devices automatically enroll in the top-level organizational unit.

## Use Chromebooks for student assessments
https://support.google.com/chrome/a/answer/3273084

We recommend you set User data to Do not erase local user data for the duration of the assessment period to avoid
student data loss if the device needs to be rebooted or loses power.

Devices > Chrome > Settings > Device settings. Go to Sign-in settings.

Click User data.

Select Do not erase all local user data.

Click Save.

If Auto-launch kiosk app is configured, when the device next starts, it immediately loads the kiosk app.

After the test is complete, the student can exit the kiosk app and sign back into a user session.

## Apply settings for kiosk apps
https://support.google.com/chrome/a/answer/9273974

After you apply any Chrome policies, users need to restart Chrome devices for the settings to take effect.

## View ChromeOS device details
https://support.google.com/chrome/a/answer/1698333

To show all devices, on the left, click All devices. Otherwise, select a child organizational unit.

At the top, click Export.

A link appears in the top right, under Your tasks.

Click Download CSV.

Use Google Sheets, or your preferred spreadsheet software, to open the CSV file.

The following attributes are included in the CSV file when you export the device list: deviceId: Device ID.
serialNumber: Serial number. orgUnitPath: Organizational unit.

Last policy sync: Date and time the device was last synchronized with the policy settings in the Admin console.

## View a device's current Chrome policies
https://support.google.com/chrome/a/answer/9024365

On a managed ChromeOS device, browse to chrome://policy.

Click Reload policies.

If the policy hasn't been set, the value is Not set.

Policies that apply to Device are device-level policies set for ChromeOS devices from the Admin console.

## Add or move columns & cells
https://support.google.com/docs/answer/54813

You can also drag a row or column to a new location.

## VLOOKUP
https://support.google.com/docs/answer/3093318

=VLOOKUP(search_key, range, index, [is_sorted])

To return a non-error value, your search key must be in the first column of the range.

index: The index of the column with the return value of the range.

FALSE = Exact match. This is recommended.

TRUE = Approximate match. This is the default if is_sorted is unspecified.

If #N/A is returned, a value isn’t found.

## Move a ChromeOS device to an organizational unit
https://support.google.com/chrome/a/answer/2978876

Check the box next to the device you want to move.

At the top, click Move.

Choose the organization that you want to move the device to.

Click Move.

## GAM
https://github.com/GAM-team/GAM

GAM is a command line tool for Google Workspace admins to manage domain and user settings quickly and easily.

## GAM: Bulk Processing
https://github.com/GAM-team/GAM/wiki/Bulk-Processing

You can make substitutions in `<GAMArgumentList>` with values from the CSV file.

An argument containing exactly `~xxx` is replaced by the value of field xxx

ERROR: Header "/Documents/GamWork/" not found in CSV headers of "Owner,id,title".

## GAM: ChromeOS Devices
https://github.com/GAM-team/GAM/wiki/ChromeOS-Devices

gam csv UpdateCrOS.csv gam update cros "~deviceId" updatenotes "~~notes~~\n#notes#"

`(org|ou <OrgUnitPath>)`
