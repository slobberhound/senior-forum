### Custom
This directory served as storage for custom css to be added to the Senior-Forum Misago Instance using the Admin Control Panel (so not done through code, but 
through the forum software itself). /assets contains images used in the custom branding, while /branding contained a series of (now deprecated) commands which would 
modify the site-title and logo of the forum using Django migrations. /branding is now deprecated, as is local_settings.py, but these pieces remain in the repository 
until the propagation of them from misago to misago-docker is complete. Upon this, /custom shall be converted to /assets and hold only image and css files.
