# Senior Forum Example Test Data
The purpose of this file is to show examples of User, Thread, and Post creation in Misago. Any test data should be committed to the *loaddevfixture.py* file.

## Standard User
*Starting near line 169:
```
johndoe = User.objects.create_user(
            "JohnDoe",
            "johndoe@example.com",
            "password",
            group=members_group,
            rank=default_rank,
        )

        johndoe.update_acl_key()
        setup_new_user(settings, johndoe)
```

## Standard Thread
*Starting near line 228, under the *threads* list variable:
```
ThreadData(
    category=first_category,
    title="Caregiver Tips",
    posts=[
        PostData(
            poster=johndoe,
            posted_at=timezone.datetime(2026, 9, 20, tzinfo=timezone.get_current_timezone()),
            content="I am a first time senior caregiver looking for tips on how to care for someone with dementia. Does anyone know any good articles or books for this?",
            content_parsed=(
                "<p>I am a first time senior caregiver looking for tips on how to care for someone with dementia. Does anyone know any good articles or books for this?</p>"
            ),
        ),
        PostData(
            poster=janicesmith,
            posted_at=timezone.datetime(2026, 9, 21, tzinfo=timezone.get_current_timezone()),
            content="I haven't personally taken care of a patient with dementia, but I have friends that do. They suggest visiting www.alzheimers.gov!",
            content_parsed=(
                "<p>I haven't personally taken care of a spatient with dementia, but I have friends that do. They suggest visiting www.alzheimers.gov!</p>"
            ),
        )
    ],
)
```