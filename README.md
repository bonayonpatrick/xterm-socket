## Enter Alpine RootFS

Run the following command in your terminal:

```bash
./proot -0 -r ./alpine-root -w / -b /dev -b /proc -b /sys /bin/sh
```

## Fix DNS Issues

If you encounter DNS errors when running `apk update` or installing packages, run this command **inside Alpine**:

```bash
echo -e "nameserver 1.1.1.1\nnameserver 8.8.8.8" > /etc/resolv.conf
```
